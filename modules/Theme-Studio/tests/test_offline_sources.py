#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_offline_sources.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Test offline source selection, integrity and the per-user fallback cache.
#:: Value:        Catch regressions in offline sources before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_offline_sources.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Test offline source selection, integrity and the per-user fallback cache.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_offline_sources.py.
Requires Python 3. Tests use disposable caches and no network or elevated access.
"""
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import studio


class OfflineSources(unittest.TestCase):
    def test_all_catalog_revisions_resolve_locally(self):
        # Check all catalog revisions resolve locally.
        manifest = json.loads(studio.SOURCE_INDEX.read_text())
        builder = runpy.run_path(str(studio.HERE / 'dev/rebuild_sources.py'))
        self.assertEqual(manifest.pop('_documentation'), builder['SOURCE_NOTES'])
        sources = [entry for entry in studio.catalog() if entry['method'] != 'bundled']
        self.assertEqual(set(manifest), {entry['id'] for entry in sources})
        with tempfile.TemporaryDirectory() as work, patch('urllib.request.urlopen', side_effect=AssertionError):

            for entry in sources:
                with self.subTest(family=entry['id']):
                    path, digest = studio.family_source(entry, Path(work))
                    kind = 'gtk' if entry['kind'] == 'theme' else 'icon'
                    self.assertEqual(path, studio.presets.ROOT / 'payload' / kind / (entry['id'] + '.tar.xz'))
                    self.assertEqual(digest, manifest[entry['id']]['sha256'])

    def test_win11_reuses_the_pack_without_a_second_source_archive(self):
        # Check win11 reuses the pack without a second source archive.
        entries = [entry for entry in studio.catalog() if entry['id'] == 'win11']
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual((entry['kind'], entry['method']), ('icons', 'bundled'))
        self.assertEqual(set(entry['profiles']), {'default', 'all-colors'})
        self.assertFalse((studio.presets.ROOT / 'payload/icon/win11.tar.xz').exists())

    def test_corrupt_mirror_is_never_used(self):
        # Check corrupt mirror is never used.
        with tempfile.TemporaryDirectory() as work, patch.object(studio.presets, 'ROOT', Path(work)), \
                patch('urllib.request.urlopen', side_effect=AssertionError):
            mirror = Path(work) / 'payload/gtk'
            mirror.mkdir(parents=True)
            entry = next(item for item in studio.catalog()
                         if item['kind'] == 'theme' and item['method'] != 'bundled')
            (mirror / (entry['id'] + '.tar.xz')).write_bytes(b'invalid')
            with self.assertRaisesRegex(studio.StudioError, 'Checksum mismatch'):
                studio.family_source(entry, Path(work))

    def test_missing_archive_falls_back_to_pinned_revision(self):
        # Check missing archive falls back to pinned revision.
        with tempfile.TemporaryDirectory() as work, patch.object(studio.presets, 'ROOT', Path(work)), \
                patch.dict('os.environ', XDG_CACHE_HOME=work), patch('urllib.request.urlopen') as download:
            download.return_value.__enter__.return_value.read.side_effect = [b'data', b'']
            entry = studio.catalog()[0]
            path, _ = studio.family_source(entry, Path(work))
            self.assertEqual(path.read_bytes(), b'data')
            cached, checksum = studio.family_source(entry, Path(work))
            self.assertEqual(cached.parent, Path(work) / 'rtd-theme-studio/gtk')
            self.assertEqual(cached.read_bytes(), b'data')
            download.assert_called_once_with(
                f"https://codeload.github.com/{entry['repository']}/tar.gz/{entry['revision']}", timeout=45)
