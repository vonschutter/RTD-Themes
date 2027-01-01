#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_standalone.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Check standalone and managed installations of sounds, icons and wallpapers, and
#::               safe upgrades.
#:: Value:        Catch regressions in standalone before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_standalone.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Check standalone and managed installations of sounds, icons and wallpapers, and safe upgrades.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_standalone.py
from the repository root. Tests use Python 3, Pillow, Bash, and disposable roots without
sudo or desktop changes. Git fixtures test managed handoff to main and busy targets. Set RTD_TEST_ARCHIVES=1 to exercise real icon bundles
with a local archive reader. No test prompts or installs system dependencies.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch
import xml.etree.ElementTree as ET

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from modules.installer import install as installer


class StandaloneTests(unittest.TestCase):
    def setUp(self):
        # Prepare disposable installation and source directories.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / 'opt/rtd'
        self.source = self.root / 'opt/.rtd-themes.test/themes'
        self.share = self.root / 'usr/share'
        self.desktop = self.share / 'applications/rtd-theme-studio.desktop'
        self.command = self.root / 'usr/local/bin/rtd-theme-studio'
        self.xml = self.share / 'gnome-background-properties/rtd-themes.xml'
        self.module = self.source / 'modules/Theme-Studio'
        (self.module / 'Media_files').mkdir(parents=True)
        (self.module / 'Media_files/rtd-theme-studio.svg').touch()
        (self.module / 'studio.py').touch()
        (self.module / 'rtd-theme-studio').touch(mode=0o755)
        archive = Path('payload/sound') / installer.sound_themes.ARCHIVE
        (self.source / archive).parent.mkdir(parents=True)
        shutil.copyfile(ROOT / archive, self.source / archive)
        catalog = {}

        for key, name in zip(installer.theme_archives.MEDIA_PACKS,
                             ['jazz.jpg', 'classic-dark.svg', 'Logon.ogg']):
            path = self.source / 'payload' / key
            path.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(path, 'w') as bundle:
                item = zipfile.ZipInfo(name)
                item.external_attr = 0o100644 << 16
                bundle.writestr(item, b'media')
            catalog[key] = dict(count=1, sha256=installer.file_digest(path))

        (self.module / 'packs.json').write_text(json.dumps({'media': catalog}))
        gallery = installer.gallery
        self.master = self.source / gallery.renderer.MASTERS / 'RTD/Red & gold.jpg'
        self.master.parent.mkdir(parents=True)
        Image.new('RGB', (320, 240), 'red').save(self.master)
        self.record = dict(sha256=installer.file_digest(self.master))
        self.data = dict(version=2, rtd={'count': 1}, categories={}, images={'RTD/Red & gold.jpg': self.record})
        (self.source / gallery.INDEX).write_text(json.dumps(self.data))
        mode = patch.dict(os.environ, RTD_WALLPAPER_SIZE='320x240')
        mode.start()
        self.addCleanup(mode.stop)
        change = patch.object(installer, 'SOURCE', self.source)
        change.start()
        self.addCleanup(change.stop)

    @staticmethod
    def icons(source, dest):
        # Collect the icon assets for comparison.
        (dest / 'Sample').mkdir(parents=True)
        (dest / 'Sample/index.theme').touch()
        return ['Sample']

    def deploy(self):
        # Stage the requested component set in a private root.
        with patch.object(installer, 'extract_icons', self.icons):
            installer.install(self.root, 'test-revision')

    def test_partial_clone_requests_only_missing_blobs(self):
        # A filtered file:// origin exercises the actual Git protocol, not a mock.
        origin = self.root / 'mirror'
        live = self.base / 'themes'
        origin.mkdir()
        (origin / 'payload').mkdir()
        (origin / 'modules/installer').mkdir(parents=True)
        shutil.copyfile(ROOT / 'modules/installer/install.py', origin / 'modules/installer/install.py')
        (origin / 'payload/same file.jpg').write_bytes(b'unchanged')
        (origin / 'payload/replaced.jpg').write_bytes(b'new master')
        (origin / 'payload/new.jpg').write_bytes(b'new image')
        (origin / 'payload/redirect.jpg').write_bytes(b'not a link')
        shutil.copytree(origin, live)
        (live / 'payload/replaced.jpg').write_bytes(b'old master')
        (live / 'payload/new.jpg').unlink()
        (live / 'payload/redirect.jpg').unlink()
        (live / 'payload/redirect.jpg').symlink_to(origin / 'payload/redirect.jpg')

        def git(*args):
            return subprocess.check_output(['git', '-C', origin, *args], text=True).strip()

        git('init', '-q', '-b', 'main')
        git('config', 'uploadpack.allowFilter', 'true')
        git('add', '.')
        git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
        for mode in ('managed', 'standalone'):
            checkout = self.root / mode
            git('clone', '--quiet', '--no-checkout', '--filter=blob:none', '--depth=1', origin.as_uri(), checkout)
            git('-C', checkout, 'sparse-checkout', 'set', '--no-cone', '/modules/installer/install.py')
            git('-C', checkout, 'read-tree', '-mu', 'HEAD')
            trace = self.root / (mode + '.trace')
            subprocess.run([sys.executable, '-I', '-B', checkout / 'modules/installer/install.py',
                            '--checkout', live, mode], check=True,
                           env=dict(os.environ, GIT_TRACE_PACKET=str(trace)))
            wants = {line.split()[-1] for line in trace.read_text().splitlines() if 'fetch> want ' in line}
            self.assertEqual(wants, {git('rev-parse', 'HEAD:payload/' + name)
                                     for name in ('new.jpg', 'replaced.jpg', 'redirect.jpg')})
            self.assertFalse(git('-C', checkout, 'status', '--porcelain'))
            for file in (origin / 'payload').iterdir():
                self.assertEqual((checkout / 'payload' / file.name).read_bytes(), file.read_bytes())
        self.assertEqual((live / 'payload/replaced.jpg').read_bytes(), b'old master')

    def test_stream_without_flags_hands_off_complete_installer(self):
        # Check stream without flags hands off complete installer.
        if not os.geteuid():
            self.skipTest('unprivileged bootstrap only')
        tool = self.root / 'sudo'
        tool.write_text('#!/bin/bash\nset -eu\n[[ $1 == -H && $2 == /bin/bash && $3 == -c ]]\n'
                        'bash -n -c "$4"\n[[ $4 == *"theme::install" ]]\necho handed-off\n')
        tool.chmod(0o755)
        result = subprocess.run(['bash'], input=(ROOT / 'plus-themes.sh').read_text(),
                                env=dict(os.environ, PATH=f'{self.root}:/usr/bin:/bin', DISPLAY=':1'),
                                text=True, capture_output=True, check=True, timeout=10)
        self.assertEqual(result.stdout.strip(), 'handed-off')

    def test_installs_shortcut_escaped_wallpaper_and_preserves_existing_icons(self):
        # Check installs shortcut escaped wallpaper and preserves existing icons.
        other = self.share / 'icons/Sample'
        other.mkdir(parents=True)
        self.deploy()
        self.assertTrue(other.is_dir() and not other.is_symlink())
        self.assertTrue((other.parent / 'RTD-Sample/index.theme').is_file())
        self.assertTrue(self.command.is_file())
        self.assertIn(f'Exec="{self.command.resolve()}"', self.desktop.read_text())
        photo = Path(ET.parse(self.xml).findtext('wallpaper/filename'))
        self.assertEqual(photo.name, 'Red & gold.jpg')
        self.assertTrue(photo.samefile(self.share / 'wallpapers' / photo.name))
        self.assertTrue(photo.samefile(self.share / 'backgrounds/RTD' / photo.name))
        self.assertEqual(json.loads((self.base / 'themes/assets/receipt.json').read_text())['revision'],
                         'test-revision')

    def test_managed_and_standalone_use_one_asset_and_launcher_plan(self):
        # Check managed and standalone use one asset and launcher plan.
        plan = self.root / 'opt/.rtd-build-test'
        dest = plan / 'tree/themes/assets'
        dest.parent.mkdir(parents=True)
        with patch.object(installer, 'extract_icons', self.icons):
            installer.stage_managed(self.base, dest, plan / 'entries', 'test-revision')
        self.assertFalse(self.base.exists() or self.share.exists())
        self.assertEqual(len(list((dest / 'sounds').rglob('*.ogg'))), 296)
        self.assertEqual(json.loads((dest / 'receipt.json').read_text())['sounds']['sets'], 18)
        entries = json.loads((plan / 'entries').read_text())
        self.deploy()
        installed = self.base / 'themes/assets/sounds'
        self.assertEqual({p.relative_to(installed): p.read_bytes() for p in installed.rglob('*.ogg')},
                         {p.relative_to(dest / 'sounds'): p.read_bytes() for p in (dest / 'sounds').rglob('*.ogg')})

        for rel, (kind, content) in entries.items():
            path = self.root / rel
            if kind == 'file':
                self.assertEqual(content, path.read_text())
            else:
                self.assertEqual(content, str(path.readlink()))

    def stage_upgrade(self, legacy=False):
        # Prepare a replacement component for the upgrade scenario.
        live = self.base / 'themes'
        def git(*args):
            # Run Git in the temporary source repository.
            return subprocess.check_output(['git', '-C', self.source, *args], text=True).strip()
        git('init', '-q', '-b', 'main')
        (self.source / '.gitignore').write_text('/assets/\n')
        git('add', '.')
        git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
        shutil.copytree(self.source, live)
        with patch.object(installer, 'extract_icons', self.icons):
            files, links = installer.prepare(self.root, live / 'assets', git('rev-parse', 'HEAD'), False)
        if legacy:
            (live / 'assets').rename(self.base / 'theme-assets')

        for path, content in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)

        for path, target in links.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if legacy and target.parent == live / 'assets/icons':
                target = self.base / 'theme-assets/icons' / target.name
            path.symlink_to(target)

        return live

    def test_standalone_migrates_existing_links_and_leaves_checkout_clean(self):
        # Check standalone migrates existing links and leaves checkout clean.
        live = self.stage_upgrade(legacy=True)
        self.deploy()
        self.assertFalse((self.base / 'theme-assets').exists())
        self.assertEqual((self.share / 'icons/Sample').readlink(), live / 'assets/icons/Sample')
        self.assertFalse((self.share / 'icons/RTD-Sample').is_symlink())
        self.assertFalse(subprocess.check_output(['git', '-C', live, 'status', '--porcelain']))

    def test_standalone_checks_local_and_generated_files_independently(self):
        # Check standalone checks local and generated files independently.
        live = self.stage_upgrade()

        for path in (live / 'personal', live / 'assets/icons/Sample/custom', live / 'wallpaper/extra.jpg'):
            path.write_text('keep')
            with self.assertRaisesRegex(ValueError, 'Local changes'):
                self.deploy()
            self.assertEqual(path.read_text(), 'keep')
            path.unlink()

        self.deploy()
        self.assertTrue((live / 'assets/receipt.json').is_file())

    def test_legacy_registration_failure_restores_old_tree_and_icon(self):
        # Check legacy registration failure restores old tree and icon.
        self.stage_upgrade(legacy=True)
        link = self.share / 'icons/Sample'
        old = link.readlink()
        original = Path.symlink_to
        def fail_new_icon(path, target):
            # Simulate failure while publishing the new icon.
            if path == link and target != old:
                raise OSError('injected')
            original(path, target)
        with patch.object(Path, 'symlink_to', fail_new_icon), self.assertRaisesRegex(OSError, 'injected'):
            self.deploy()
        self.assertEqual(link.readlink(), old)
        self.assertTrue((link / 'index.theme').is_file())
        self.assertFalse((self.base / 'themes/assets').exists())

    def test_wallpapers_register_only_the_selected_size_and_native_loop(self):
        # Check wallpapers register only the selected size and native loop.
        gallery = installer.gallery
        index = self.source / gallery.INDEX
        index.parent.mkdir(parents=True, exist_ok=True)
        self.data['categories']['Travel'] = 2
        for title in ('Land & Sea', 'Winter'):
            self.data['images'][f'Travel/{title}.jpg'] = dict(self.record, source='RTD/Red & gold.jpg')
        index.write_text(json.dumps(self.data))
        with patch.dict(os.environ, RTD_WALLPAPER_SIZE='1920x1080'):
            self.deploy()
        assets = self.base / 'themes/assets'
        receipt = json.loads((assets / 'receipt.json').read_text())
        self.assertEqual(receipt['collection']['size'], '1920x1080')
        self.assertEqual(receipt['rtd_wallpapers']['size'], '1920x1080')
        self.assertEqual(receipt['expanded']['wallpaper/Red & gold.jpg'], installer.file_digest(self.base / 'themes/wallpaper/Red & gold.jpg'))
        folder = self.share / 'backgrounds/RTD Collections/Travel'
        paths = {Path(p.text) for p in ET.parse(self.xml).iter('filename')}
        self.assertEqual(len(paths), 4)
        self.assertTrue(all(path.is_file() for path in paths))
        slides = ET.parse(folder / 'RTD Travel Slideshow.xml')
        self.assertEqual(len(slides.findall('static')), 2)
        self.assertTrue(Path(slides.findtext('static/file')).samefile(folder / 'Land & Sea.jpg'))

    def test_unchanged_rtd_set_is_reused_without_downloading(self):
        # Check unchanged RTD set is reused without downloading.
        live = self.stage_upgrade()
        with patch.object(installer.gallery.renderer, 'render', side_effect=AssertionError('unexpected render')):
            self.deploy()
        self.assertEqual(installer.file_digest(live / 'wallpaper/Red & gold.jpg'), self.record['sha256'])

    def test_corrupt_master_blocks_release(self):
        self.master.write_bytes(b'damaged')
        with self.assertRaisesRegex(installer.gallery.StudioError, 'master'):
            self.deploy()
        self.assertFalse(self.desktop.exists())

    def test_expanded_media_integrity_blocks_unexpected_content_and_preserves_local_edits(self):
        # Check expanded media integrity blocks unexpected content and preserves local
        # edits.
        live = self.stage_upgrade()
        photo = live / 'wallpaper/Red & gold.jpg'
        photo.write_bytes(b'personal')
        with self.assertRaisesRegex(ValueError, 'Local changes'):
            self.deploy()
        self.assertEqual(photo.read_bytes(), b'personal')

    def test_untrusted_zip_names_and_links_never_escape_staging(self):
        # Check untrusted zip names and links never escape staging.
        key = 'wallpaper/Plus98.zip'
        archive = self.source / 'payload' / key

        for name, mode in (('../escaped.jpg', 0o100644), ('link.jpg', 0o120777)):
            with self.subTest(name=name):
                with zipfile.ZipFile(archive, 'w') as bundle:
                    item = zipfile.ZipInfo(name)
                    item.external_attr = mode << 16
                    bundle.writestr(item, b'unexpected')
                record = dict(count=1, sha256=installer.file_digest(archive))
                with self.assertRaisesRegex(installer.theme_archives.StudioError, 'Invalid media'):
                    installer.theme_archives.unpack_media(self.source, key, self.root / 'out', record)
                self.assertFalse((self.root / 'escaped.jpg').exists())

    def test_media_archive_damage_stops_publication(self):
        # Check media archive damage stops publication.
        (self.source / 'payload/wallpaper/Plus98.zip').write_bytes(b'broken')
        with self.assertRaisesRegex(installer.theme_archives.StudioError, 'Checksum mismatch'):
            self.deploy()
        self.assertFalse(self.base.joinpath('themes').exists())
        self.assertFalse(self.share.exists())

    def test_every_payload_is_compressed_and_has_an_integrity_record(self):
        # Check every payload is compressed and has an integrity record.
        from terminal_assets import FONT_ARCHIVE, FONT_SHA, BASH_ARCHIVE, BASH_SHA
        payload = ROOT / 'payload'
        module = ROOT / 'modules/Theme-Studio'
        gallery = installer.gallery
        index = json.loads((ROOT / gallery.INDEX).read_text())
        packs = json.loads((module / 'packs.json').read_text())
        sources = json.loads((module / 'sources.json').read_text())
        expected = {payload / key: value for key, value in packs['archives'].items()}
        expected.update({payload / key: record['sha256'] for key, record in packs['media'].items()})
        expected.update({FONT_ARCHIVE: FONT_SHA, BASH_ARCHIVE: BASH_SHA,
                         payload / 'sound' / installer.sound_themes.ARCHIVE: installer.sound_themes.ARCHIVE_SHA256})

        for entry in json.loads((module / 'catalog.json').read_text()):
            if entry['method'] != 'bundled':
                kind = 'gtk' if entry['kind'] == 'theme' else 'icon'
                expected[payload / kind / (entry['id'] + '.tar.xz')] = sources[entry['id']]['sha256']

        self.assertEqual(index['rtd']['count'], 87)
        for name, record in index['images'].items():
            expected[ROOT / gallery.renderer.MASTERS / record.get('source', name)] = record['sha256']

        actual = {p for p in payload.rglob('*') if p.is_file()} - {ROOT / gallery.INDEX}
        self.assertEqual(actual, set(expected))

        for path, digest in expected.items():
            self.assertTrue(path.name.endswith(('.zip', '.7z', '.tar.xz', '.jpg', '.png')), path)
            self.assertEqual(installer.file_digest(path), digest, path)

    def test_sound_archive_damage_stops_publication(self):
        # Check sound archive damage stops publication.
        (self.source / 'payload/sound' / installer.sound_themes.ARCHIVE).write_bytes(b'broken')
        with self.assertRaisesRegex(installer.sound_themes.StudioError, 'Checksum mismatch'):
            self.deploy()
        self.assertFalse(self.desktop.exists())
        self.assertFalse((self.base / 'themes/assets').exists())

    def test_managed_install_cannot_be_modified_by_standalone_writer(self):
        # Check managed install cannot be modified by standalone writer.
        self.base.mkdir()
        (self.base / '.rtd-install.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'RTD Setup'):
            self.deploy()
        self.assertFalse(self.share.exists())

    def test_only_exact_previous_wallpaper_catalogs_match(self):
        # Check only exact previous wallpaper catalogs match.
        folder = self.base / 'themes/wallpaper'
        name = 'Red & gold.jpg'
        self.xml.parent.mkdir(parents=True)
        old = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">\n'
               '<!-- RTD Themes -->\n<wallpapers>\n  <wallpaper>\n'
               '    <name>Red &amp; gold</name>\n'
               f'    <filename>{folder}/Red &amp; gold.jpg</filename>\n'
               '    <options>zoom</options>\n  </wallpaper>\n</wallpapers>\n')
        recent = installer.wallpaper_xml([folder / name], self.xml.parent)

        for text in (old, recent.replace('<!-- X-RTD-Managed=true -->\n', '')):
            self.xml.write_bytes(text.encode())
            self.assertEqual(installer.legacy_catalog_digest(self.xml, folder, [name]),
                             hashlib.sha256(text.encode()).hexdigest())

        for text in (old.replace('zoom', 'scaled'), old.replace('\n', '\r\n'), '<wallpapers/>'):
            self.xml.write_bytes(text.encode())
            self.assertIsNone(installer.legacy_catalog_digest(self.xml, folder, [name]))

        self.xml.unlink()
        other = self.root / 'local.xml'
        other.write_text(old)
        self.xml.symlink_to(other)
        self.assertIsNone(installer.legacy_catalog_digest(self.xml, folder, [name]))

    def test_bootstrap_hands_managed_updates_to_current_setup_with_saved_selection(self):
        # Check bootstrap hands managed updates to current setup with saved selection.
        self.base.mkdir()
        (self.base / '.rtd-install.json').write_text('{}')
        installed = self.base / 'rtd-me.sh.cmd'
        installed.write_text('exit 99\n')  # The installed copy can predate sparse downloads.
        repo = self.root / 'RTD-Setup'
        repo.mkdir()
        (repo / installed.name).write_text('core_rev=main\nprintf "%s\\n" "$@"\nexit "${OUTCOME:-0}"\n')

        for args in (['init', '-q', '-b', 'main'], ['add', '.'],
                     ['-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'main']):
            subprocess.run(['git', '-C', repo, *args], check=True)

        env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0=f'url.{repo.as_uri()}.insteadOf',
                   GIT_CONFIG_VALUE_0='https://github.com/vonschutter/RTD-Setup.git',
                   GIT_ALLOW_PROTOCOL='file')

        for saved, expected, status in (('core,desktop', 'core,desktop,themes', 0),
                                         ('core,desktop,themes,templates', 'core,desktop,themes,templates', 75)):
            (self.base / '.rtd-components').write_text(saved + '\n')
            result = subprocess.run(['bash', ROOT / 'plus-themes.sh', '--install', '--root', self.root],
                                    env=dict(env, OUTCOME=str(status)), capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, status, result.stderr)
            self.assertEqual(result.stdout.splitlines()[-5:],
                             ['--components', expected, '--update', '--root', str(self.root)])
            self.assertEqual(installed.read_text(), 'exit 99\n')
            self.assertFalse(list((self.root / 'opt').glob('.rtd-themes.????????')))

        self.assertFalse(self.share.exists())

    def test_standalone_contention_does_not_prepare_assets(self):
        # Check standalone contention does not prepare assets.
        # Use the real entry point with only a disposable checkout and lock.
        shutil.copytree(ROOT / 'modules', self.source / 'modules', dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('Media_files', 'tests', '__pycache__'))
        index = self.source / installer.gallery.INDEX
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text('{}')
        with (self.root / 'opt/.rtd-themes.lock').open('a') as holder:
            fcntl.flock(holder, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = subprocess.run([sys.executable, '-I', '-B', self.source / 'modules/installer/install.py',
                                     self.root, 'test'], text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 75, result.stderr)
        self.assertIn('Another RTD Themes installation is running', result.stderr)
        self.assertFalse(self.base.exists() or self.share.exists())

    def test_redirected_missing_reader_never_installs_a_host_package(self):
        # Check redirected missing reader never installs a host package.
        with patch.object(installer, 'extract_icons', side_effect=installer.theme_archives.MissingReader), \
                patch('install_support.install_reader', side_effect=AssertionError), \
                self.assertRaises(installer.theme_archives.MissingReader):
            installer.install(self.root, 'test')
        self.assertFalse(self.share.exists())

    def test_unrelated_tree_is_never_replaced(self):
        # Check unrelated tree is never replaced.
        (self.base / 'themes').mkdir(parents=True)
        personal = self.base / 'themes/personal'
        personal.write_text('keep')
        with self.assertRaisesRegex(ValueError, 'not a standalone'):
            self.deploy()
        self.assertEqual(personal.read_text(), 'keep')

    def test_failure_during_registration_restores_previous_state(self):
        # Check failure during registration restores previous state.
        self.xml.parent.mkdir(parents=True)
        self.xml.write_text('<!-- RTD Themes -->\n<wallpapers/>')
        with patch.object(Path, 'symlink_to', side_effect=OSError('injected')):
            with self.assertRaisesRegex(OSError, 'injected'):
                self.deploy()
        self.assertEqual(self.xml.read_text(), '<!-- RTD Themes -->\n<wallpapers/>')
        self.assertFalse(self.desktop.exists())
        self.assertFalse((self.base / 'themes').exists())
        self.assertTrue(self.module.is_dir())

    def test_no_reader_defers_to_bootstrap_not_gui(self):
        # Check no reader defers to bootstrap not GUI.
        with patch.object(shutil, 'which', return_value=None), \
                patch.object(installer.theme_archives.requirements, 'require', side_effect=AssertionError):
            readers = installer.theme_archives.archive_readers(install=False)
            self.assertEqual(next(readers), 'GnomeAutoar')
            with self.assertRaises(installer.theme_archives.MissingReader):
                next(readers)

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'uses all seven bundled icon archives')
    def test_all_icon_archives_publish_resolvable_themes(self):
        # Check all icon archives publish resolvable themes.
        icons = self.root / 'icons'
        names = installer.extract_icons(ROOT, icons)
        self.assertEqual(len(names), 40)

        for name in names:
            self.assertIn('[Icon Theme]', (icons / name / 'index.theme').read_text())

        for name in ('Arc-icon-theme', 'Chicago95', 'WhiteSur-dark', 'Vimix', 'Flatery-Black-Dark',
                     'Windows-10-Icons', 'Windows-11-Icons'):
            self.assertIn(name, names)

        self.assertTrue((icons / 'Flatery-Black-Dark/apps').is_dir())
        self.assertTrue((icons / 'Vimix-dark/cursors/left_ptr').is_file())
        self.assertFalse(list(icons.rglob('install.sh')))
