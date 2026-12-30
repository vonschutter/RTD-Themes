"""Test offline source selection, integrity and the per-user fallback cache.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_offline_sources.py.
Requires Python 3. Tests use disposable caches and no network or elevated access.
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import studio


class OfflineSources(unittest.TestCase):
    def test_all_catalog_revisions_resolve_locally(self):
        mirror = studio.presets.ROOT / 'archive'
        manifest = json.loads((mirror / 'manifest.json').read_text())
        sources = [entry for entry in studio.catalog() if entry['method'] != 'bundled']
        self.assertEqual(set(manifest), {entry['id'] for entry in sources})
        with tempfile.TemporaryDirectory() as work, patch('urllib.request.urlopen', side_effect=AssertionError):
            for entry in sources:
                with self.subTest(family=entry['id']):
                    path, digest = studio.family_source(entry, Path(work))
                    kind = 'gtk' if entry['kind'] == 'theme' else 'icon'
                    self.assertEqual(path, mirror.parent / kind / (entry['id'] + '.tar.xz'))
                    self.assertEqual(digest, manifest[entry['id']]['sha256'])

    def test_win11_reuses_the_pack_without_a_second_source_archive(self):
        entries = [entry for entry in studio.catalog() if entry['id'] == 'win11']
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual((entry['kind'], entry['method']), ('icons', 'bundled'))
        self.assertEqual(set(entry['profiles']), {'default', 'all-colors'})
        self.assertFalse((studio.presets.ROOT / 'icon/win11.tar.xz').exists())

    def test_corrupt_mirror_is_never_used(self):
        with tempfile.TemporaryDirectory() as work, patch.object(studio.presets, 'ROOT', Path(work)), \
                patch('urllib.request.urlopen', side_effect=AssertionError):
            mirror = Path(work) / 'archive'
            mirror.mkdir()
            entry = studio.catalog()[0]
            (mirror / 'manifest.json').write_text(json.dumps({entry['id']: dict(entry, sha256='wrong')}))
            (mirror / (entry['id'] + '.tar.xz')).write_bytes(b'invalid')
            with self.assertRaisesRegex(studio.StudioError, 'Checksum mismatch'):
                studio.family_source(entry, Path(work))

    def test_missing_archive_falls_back_to_pinned_revision(self):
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
