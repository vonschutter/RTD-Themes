"""Check standalone and managed installations of sounds, icons and wallpapers, and safe upgrades.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_standalone.py
from the repository root. Tests use Python 3, Bash, and disposable roots without
sudo or desktop changes. Set RTD_TEST_ARCHIVES=1 to exercise real icon bundles
with a local archive reader. No test prompts or installs system dependencies.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from modules.installer import install as installer


class StandaloneTests(unittest.TestCase):
    def setUp(self):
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
        (self.source / 'sound').mkdir()
        archive = Path('sound') / installer.sound_themes.ARCHIVE
        shutil.copyfile(ROOT / archive, self.source / archive)
        (self.source / 'wallpaper').mkdir()
        (self.source / 'wallpaper/Red & gold.jpg').touch()
        change = patch.object(installer, 'SOURCE', self.source)
        change.start()
        self.addCleanup(change.stop)

    @staticmethod
    def icons(source, dest):
        (dest / 'Sample').mkdir(parents=True)
        (dest / 'Sample/index.theme').touch()
        return ['Sample']

    def deploy(self):
        with patch.object(installer, 'extract_icons', self.icons):
            installer.install(self.root, 'test-revision')

    def test_stream_without_flags_hands_off_complete_installer(self):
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
        live = self.base / 'themes'
        def git(*args):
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
        live = self.stage_upgrade(legacy=True)
        self.deploy()
        self.assertFalse((self.base / 'theme-assets').exists())
        self.assertEqual((self.share / 'icons/Sample').readlink(), live / 'assets/icons/Sample')
        self.assertFalse((self.share / 'icons/RTD-Sample').is_symlink())
        self.assertFalse(subprocess.check_output(['git', '-C', live, 'status', '--porcelain']))

    def test_standalone_checks_local_and_generated_files_independently(self):
        live = self.stage_upgrade()
        for path in (live / 'personal', live / 'assets/icons/Sample/custom'):
            path.write_text('keep')
            with self.assertRaisesRegex(ValueError, 'Local changes'):
                self.deploy()
            self.assertEqual(path.read_text(), 'keep')
            path.unlink()
        self.deploy()
        self.assertTrue((live / 'assets/receipt.json').is_file())

    def test_legacy_registration_failure_restores_old_tree_and_icon(self):
        self.stage_upgrade(legacy=True)
        link = self.share / 'icons/Sample'
        old = link.readlink()
        original = Path.symlink_to
        def fail_new_icon(path, target):
            if path == link and target != old:
                raise OSError('injected')
            original(path, target)
        with patch.object(Path, 'symlink_to', fail_new_icon), self.assertRaisesRegex(OSError, 'injected'):
            self.deploy()
        self.assertEqual(link.readlink(), old)
        self.assertTrue((link / 'index.theme').is_file())
        self.assertFalse((self.base / 'themes/assets').exists())

    def test_wallpapers_register_only_the_selected_size_and_native_loop(self):
        import zipfile
        gallery = installer.gallery
        index = self.source / gallery.INDEX
        index.parent.mkdir(parents=True, exist_ok=True)
        archive = self.source / gallery.PAYLOAD / '1920x1080/Collection-01.7z'
        archive.parent.mkdir(parents=True)
        with zipfile.ZipFile(archive, 'w') as bundle:
            for title in ('Land & Sea', 'Winter'):
                bundle.writestr(f'Collection-01/Travel/{title}.jpg', b'picture')
        index.write_text(json.dumps({'categories': {'Travel': 2}, 'packs': {
            '1920x1080': {archive.name: installer.file_digest(archive)}, '3840x2160': {'missing': ''}}}))
        with patch.dict(os.environ, RTD_WALLPAPER_SIZE='1920x1080'):
            self.deploy()
        assets = self.base / 'themes/assets'
        receipt = json.loads((assets / 'receipt.json').read_text())
        self.assertEqual(receipt['collection']['size'], '1920x1080')
        folder = self.share / 'backgrounds/RTD Collections/Travel'
        paths = {Path(p.text) for p in ET.parse(self.xml).iter('filename')}
        self.assertEqual(len(paths), 4)
        self.assertTrue(all(path.is_file() for path in paths))
        slides = ET.parse(folder / 'RTD Travel Slideshow.xml')
        self.assertEqual(len(slides.findall('static')), 2)
        self.assertTrue(Path(slides.findtext('static/file')).samefile(folder / 'Land & Sea.jpg'))

    def test_sound_archive_damage_stops_publication(self):
        (self.source / 'sound' / installer.sound_themes.ARCHIVE).write_bytes(b'broken')
        with self.assertRaisesRegex(installer.sound_themes.StudioError, 'Checksum mismatch'):
            self.deploy()
        self.assertFalse(self.desktop.exists())
        self.assertFalse((self.base / 'themes/assets').exists())

    def test_managed_install_cannot_be_modified_by_standalone_writer(self):
        self.base.mkdir()
        (self.base / '.rtd-install.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'RTD Setup'):
            self.deploy()
        self.assertFalse(self.share.exists())

    def test_only_exact_previous_wallpaper_catalogs_match(self):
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

    def test_bootstrap_hands_managed_updates_to_setup_with_saved_selection(self):
        self.base.mkdir()
        (self.base / '.rtd-install.json').write_text('{}')
        (self.base / '.rtd-components').write_text('core,desktop\n')
        (self.base / 'rtd-me.sh.cmd').write_text('printf "%s\\n" "$@"\n')
        result = subprocess.run(['bash', ROOT / 'plus-themes.sh', '--install', '--root', self.root],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.splitlines(),
                         ['--components', 'core,desktop,themes', '--update', '--root', str(self.root)])
        self.assertFalse(self.share.exists())

    def test_redirected_missing_reader_never_installs_a_host_package(self):
        with patch.object(installer, 'extract_icons', side_effect=installer.theme_archives.MissingReader), \
                patch('install_support.install_reader', side_effect=AssertionError), \
                self.assertRaises(installer.theme_archives.MissingReader):
            installer.install(self.root, 'test')
        self.assertFalse(self.share.exists())

    def test_unrelated_tree_is_never_replaced(self):
        (self.base / 'themes').mkdir(parents=True)
        personal = self.base / 'themes/personal'
        personal.write_text('keep')
        with self.assertRaisesRegex(ValueError, 'not a standalone'):
            self.deploy()
        self.assertEqual(personal.read_text(), 'keep')

    def test_failure_during_registration_restores_previous_state(self):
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
        with patch.object(shutil, 'which', return_value=None), \
                patch.object(installer.theme_archives.requirements, 'require', side_effect=AssertionError):
            readers = installer.theme_archives.archive_readers(install=False)
            self.assertEqual(next(readers), 'GnomeAutoar')
            with self.assertRaises(installer.theme_archives.MissingReader):
                next(readers)

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'uses all seven bundled icon archives')
    def test_all_icon_archives_publish_resolvable_themes(self):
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
