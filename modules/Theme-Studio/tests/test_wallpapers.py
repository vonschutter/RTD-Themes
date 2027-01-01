#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_wallpapers.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Check selective staging, GNOME timing and wallpaper-only Undo without desktop
#::               writes.
#:: Value:        Catch regressions in wallpapers before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_wallpapers.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Check selective staging, GNOME timing and wallpaper-only Undo without desktop writes.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_wallpapers.py.
Requires Python 3 and Git; PyGObject enables the GNOME parser check. Set RTD_TEST_ARCHIVES=1
for complete offline 7-Zip verification with GdkPixbuf from a full checkout.
These checks cover both screen-specific galleries and use no sudo or network.
"""
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import presets
import wallpapers as gallery
from studio import BACKGROUND, Studio, StudioError, file_digest
from test_presets import Settings


class WallpaperTests(unittest.TestCase):
    def setUp(self):
        # Prepare sample wallpapers and isolated desktop settings.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = patch.dict(os.environ, HOME=temp.name, XDG_DATA_HOME=str(self.home / 'data'),
                         XDG_STATE_HOME=str(self.home / 'state'), XDG_CONFIG_HOME=str(self.home / 'config'))
        env.start()
        self.addCleanup(env.stop)
        self.settings = Settings()
        self.studio = Studio(settings=self.settings)
        self.paths = [self.home / name for name in ('Blue & Gold.jpg', 'Snow <day>.png', 'Green.jpg')]

        for path in self.paths:
            path.write_bytes(b'picture')

        self.manifest = json.loads((presets.ROOT / gallery.INDEX).read_text())

    def test_aspect_and_resolution(self):
        # Check aspect and resolution.
        self.assertIn('wallpapers.py', self.manifest['_documentation']['how_it_works'])
        sizes = self.manifest['packs']
        self.assertEqual(len(sizes), 10)
        _, rtd = gallery.select_packs(presets.ROOT, '5120x1440')
        self.assertEqual(rtd, '5120x1440')
        self.assertEqual(gallery.nearest('5120x1440', sizes), '3440x1440')
        self.assertEqual(sum(self.manifest['categories'].values()), 846)

        for size in sizes:
            self.assertEqual(gallery.nearest(size, sizes), size)

        for size, expected in [('1080x1920', '1920x1080'), ('2077x1261', '1920x1200'),
                               ('5120x1440', '3440x1440'), ('1366x768', '1920x1080')]:
            self.assertEqual(gallery.nearest(size, sizes), expected)

        with patch.dict(os.environ, RTD_WALLPAPER_SIZE='2560x1600'):
            self.assertEqual(gallery.display_size(), '2560x1600')

    def test_loop_escapes_paths_and_includes_fade_in_interval(self):
        # Check loop escapes paths and includes fade in interval.
        xml = gallery.slideshow_xml(self.paths, 600, 5)
        root = ET.fromstring(xml)
        self.assertEqual([x.text for x in root.findall('static/file')], list(map(str, self.paths)))
        self.assertEqual(float(root.findtext('static/duration')), 595)
        self.assertEqual(root.findall('transition/to')[-1].text, str(self.paths[0]))
        self.assertEqual(sum(float(n.text) for n in root.findall('*/duration')), 1800)
        fixed = gallery.slideshow_xml(self.paths[:2], 60, 0, daily=True, start=datetime(2027, 1, 1))
        root = ET.fromstring(fixed)
        self.assertEqual(root.findtext('starttime/hour'), '6')
        self.assertFalse(root.findall('transition'))
        with self.assertRaises(StudioError):
            gallery.slideshow_xml(self.paths * 1000, 60, 30, daily=True)
        self.assertEqual(sum(float(n.text) for n in root.findall('*/duration')), 86400)

    def test_native_parser(self):
        # Check native parser.
        # libgnome-desktop 3 uses GTK3. Keep it out of the GTK4 test process.
        path = self.home / 'show.xml'
        path.write_bytes(gallery.slideshow_xml(self.paths, 120, 10))
        code = """
import sys
try:
    import gi
    gi.require_version('GnomeDesktop', '3.0')
    from gi.repository import GnomeDesktop
except (ImportError, ValueError):
    sys.exit(77)
show = GnomeDesktop.BGSlideShow.new(sys.argv[1])
assert show.load()
assert show.get_num_slides() == 6 and show.get_total_duration() == 360
assert show.get_current_slide(1920, 1080)[3] in sys.argv[2:]
"""
        result = subprocess.run([sys.executable, '-B', '-c', code, path, *self.paths])
        if result.returncode == 77:
            self.skipTest('GNOME desktop parser is unavailable')
        self.assertEqual(result.returncode, 0)

    def test_dark_only_custom_selection_and_undo(self):
        # Check dark only custom selection and undo.
        gallery.apply(self.studio, self.paths + self.paths, appearance='dark', minutes=2)
        self.assertNotIn((BACKGROUND, 'picture-uri'), self.settings.values)
        old = self.settings.get(BACKGROUND, 'picture-uri-dark')
        file = Path(unquote(urlsplit(old.strip("'")).path))
        self.assertEqual(len(ET.parse(file).findall('static')), 3)
        gallery.apply(self.studio, self.paths[:1])
        self.assertEqual(self.settings.get(BACKGROUND, 'picture-uri'), repr(self.paths[0].as_uri()))
        self.studio.recover(True)
        self.assertEqual(self.settings.get(BACKGROUND, 'picture-uri-dark'), old)
        self.assertTrue(file.is_file())

    def test_invalid_selection_does_not_change_settings(self):
        # Check invalid selection does not change settings.
        initial = self.settings.values.copy()

        for paths in ([], [self.home / 'gone.png'], [self.home / 'untrusted.xml']):
            with self.assertRaises(StudioError):
                gallery.apply(self.studio, paths)

        with self.assertRaises(StudioError):
            gallery.apply(self.studio, self.paths, minutes=0)
        self.assertEqual(self.settings.values, initial)

    def test_guest_upgrade_reuses_only_verified_images_without_network(self):
        # Check guest upgrade reuses only verified images without network.
        old = self.home / 'old'
        folder = old / 'Travel'
        folder.mkdir(parents=True)
        photo = folder / 'Sky.jpg'
        photo.write_bytes(b'correct')
        (folder / 'old.xml').write_text('outdated')
        size = '1920x1200'
        manifest = {'images_sha256': {size: gallery.image_digest(old)}, 'categories': {'Travel': 1}}
        with patch.object(gallery, 'materialize', side_effect=AssertionError('unexpected fetch')):
            fresh = self.home / 'fresh'
            self.assertTrue(gallery.reuse_collection(old, fresh, manifest, size))
            self.assertEqual(list(fresh.rglob('*.xml')), [])
            self.assertEqual((fresh / 'Travel/Sky.jpg').read_bytes(), b'correct')
            photo.write_bytes(b'changed')
            self.assertFalse(gallery.reuse_collection(old, self.home / 'failed', manifest, size))
            self.assertFalse((self.home / 'failed').exists())
            photo.unlink()
            photo.symlink_to(fresh / 'Travel/Sky.jpg')
            self.assertFalse(gallery.reuse_collection(old, self.home / 'linked', manifest, size))

    def test_public_sparse_checkout_gets_only_missing_files_without_git_fetch(self):
        # Check public sparse checkout gets only missing files without git fetch.
        size = '1920x1200'
        folder = self.home / gallery.PAYLOAD / size
        folder.mkdir(parents=True)
        (self.home / '.git/info').mkdir(parents=True)
        (self.home / '.git/info/sparse-checkout').touch()
        local = folder / 'Collection-01.7z'
        local.write_bytes(b'local')
        remote = 'Collection-02.7z'
        body = b'public file'
        packs = {local.name: file_digest(local), remote: hashlib.sha256(body).hexdigest()}
        url = 'https://github.com/vonschutter/RTD-Themes.git'
        reply = io.BytesIO(body)
        reply.url = 'https://raw.githubusercontent.com/'
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, stdout=url)) as git, \
                patch('urllib.request.urlopen', return_value=reply) as get:
            paths = gallery.materialize(self.home, size, packs, self.home)
        get.assert_called_once_with(f'{reply.url}vonschutter/RTD-Themes/main/{gallery.PAYLOAD}/{size}/{remote}',
                                    timeout=60)
        self.assertEqual(git.call_count, 1)
        self.assertEqual(paths[local.name], local)
        self.assertEqual(paths[remote].read_bytes(), body)

    def test_failed_public_download_uses_noninteractive_git_and_surfaces_failure(self):
        # Check failed public download uses noninteractive git and surfaces failure.
        size = '1920x1200'
        (self.home / '.git/info').mkdir(parents=True)
        (self.home / '.git/info/sparse-checkout').touch()
        bad = io.BytesIO(b'incomplete')
        bad.url = 'https://raw.githubusercontent.com/'
        origin = subprocess.CompletedProcess([], 0, stdout='https://github.com/vonschutter/RTD-Themes.git')
        with patch.object(subprocess, 'run', side_effect=[origin, subprocess.CalledProcessError(1, 'git')]) as git, \
                patch('urllib.request.urlopen', side_effect=[OSError('network'), bad, OSError('network')]) as get, \
                patch('time.sleep'), self.assertRaisesRegex(StudioError, '1920x1200.*raw.githubusercontent.com'):
            gallery.materialize(self.home, size, self.manifest['packs'][size], self.home)
        self.assertEqual(get.call_count, 3)
        self.assertEqual(git.call_args.kwargs['env']['GIT_TERMINAL_PROMPT'], '0')
        self.assertEqual(git.call_args.args[0][-1], f'HEAD:{gallery.PAYLOAD}/{size}/Collection-01.7z')

    def test_local_sparse_mirror_never_requests_github(self):
        # Check local sparse mirror never requests github.
        (self.home / '.git/info').mkdir(parents=True)
        (self.home / '.git/info/sparse-checkout').touch()
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, stdout='/mirror')) as git, \
                patch('urllib.request.urlopen', side_effect=AssertionError):
            gallery.materialize(self.home, '1920x1200', self.manifest['packs']['1920x1200'], self.home)
        self.assertEqual(git.call_count, 1 + len(self.manifest['packs']['1920x1200']))

    def test_local_git_fallback_selects_one_size_in_both_sparse_modes(self):
        # Check local git fallback selects one size in both sparse modes.
        # A plain git clone --sparse uses cone mode. Setup uses --no-cone
        # so that it can omit variant directories from an otherwise full checkout.
        origin = self.home / 'mirror'
        subprocess.run(['git', 'init', '-q', '-b', 'main', origin], check=True)

        for size in ('1920x1200', '3840x2160'):
            path = origin / gallery.PAYLOAD / size / 'Collection-01.7z'
            path.parent.mkdir(parents=True)
            path.write_bytes(b'local pack')
            (path.parent / 'RTD.7z').write_bytes(b'RTD only')

        subprocess.run(['git', '-C', origin, 'add', '.'], check=True)
        subprocess.run(['git', '-C', origin, '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                        'commit', '-qm', 'fixture'], check=True)

        for mode in ('cone', 'no-cone'):
            with self.subTest(mode=mode), patch('urllib.request.urlopen', side_effect=AssertionError):
                source = self.home / mode
                subprocess.run(['git', 'clone', '-q', '--sparse', origin, source], check=True)
                if mode == 'no-cone':
                    subprocess.run(['git', '-C', source, 'sparse-checkout', 'set', '--no-cone',
                                    '/*', '!/payload/*/variants/'], check=True)
                rtd = gallery.materialize(source, '1920x1200',
                                          {'RTD.7z': hashlib.sha256(b'RTD only').hexdigest()}, self.home)
                self.assertEqual(rtd['RTD.7z'].read_bytes(), b'RTD only')
                self.assertFalse((source / gallery.PAYLOAD).exists())
                name = 'Collection-01.7z'
                files = gallery.materialize(source, '1920x1200', {name: file_digest(path)}, self.home)
                self.assertEqual(files[name].read_bytes(), b'local pack')
                self.assertFalse((source / gallery.PAYLOAD).exists())

    def test_wrong_digest_aborts_before_extraction(self):
        # Check wrong digest aborts before extraction.
        size = '1920x1080'
        folder = self.home / gallery.PAYLOAD / size
        folder.mkdir(parents=True)

        for name in self.manifest['packs'][size]:
            (folder / name).write_bytes(b'corrupt')

        with self.assertRaisesRegex(StudioError, 'Unexpected contents'):
            gallery.unpack(self.home, self.home / 'gallery', self.manifest, size)

    def test_rtd_cache_selects_only_the_requested_size(self):
        # Check RTD cache selects only the requested size.
        with patch.dict(os.environ, XDG_CACHE_HOME=str(self.home / 'cache')), \
                patch.object(gallery, 'display_size', return_value='2077x1261'), \
                patch.object(gallery, 'materialize', wraps=gallery.materialize) as fetch:
            first = gallery.rtd_directory()
            self.assertEqual(fetch.call_args.args[1], '1920x1200')
            self.assertEqual(list(fetch.call_args.args[2]), ['RTD.7z'])
            self.assertEqual(len(gallery.pictures(first)), 87)
            self.assertEqual(first, gallery.rtd_directory())
            self.assertEqual(fetch.call_count, 1)
            with patch.object(gallery, 'display_size', return_value='3440x1440'):
                second = gallery.rtd_directory()
            self.assertNotEqual(first, second)
            self.assertNotEqual(file_digest(first / 'Redmond.png'), file_digest(second / 'Redmond.png'))
            self.assertTrue((first / 'MojaveNight.jpg').is_file())

    def test_installed_rtd_does_not_need_archives_or_display_probes(self):
        # Check installed RTD does not need archives or display probes.
        (self.home / 'assets').mkdir()
        (self.home / 'assets/receipt.json').write_text('{}')
        (self.home / 'payload').mkdir()
        with patch.object(presets, 'ROOT', self.home), patch.object(gallery, 'display_size', side_effect=AssertionError):
            self.assertEqual(gallery.rtd_directory(), self.home / 'wallpaper')

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'requires the complete source collection')
    def test_rtd_display_packs_preserve_paths_and_aspect_without_upscaling(self):
        # Check RTD display packs preserve paths and aspect without upscaling.
        import gi
        gi.require_version('GdkPixbuf', '2.0')
        from gi.repository import GdkPixbuf

        names = None
        previous = None

        for size in self.manifest['rtd']['variants']:
            with self.subTest(size=size):
                w, h = map(int, size.split('x'))
                folder = self.home / size
                hashes = gallery.stage_rtd(presets.ROOT, folder, self.manifest, size, previous=previous)
                self.assertEqual(len(hashes), 87)
                self.assertTrue({'MojaveDay.jpg', 'MojaveNight.jpg', 'Redmond.png'} <= hashes.keys())
                if names is not None:
                    self.assertEqual(set(hashes), names)
                names = set(hashes)
                previous = folder

                for path in folder.iterdir():
                    kind, width, height = GdkPixbuf.Pixbuf.get_file_info(str(path))
                    self.assertTrue(kind, path.name)
                    if path.name.startswith('Ubuntu-calendar-'):
                        continue  # Installed URI compatibility; see the gallery check below.
                    self.assertLessEqual(width, w)
                    self.assertLessEqual(height, h)
                    self.assertLessEqual(abs(width * h - height * w), max(w, h), path.name)
                    if path.name == 'RTD_Wallpaper_Steampunk_Ship_8k.jpg':
                        self.assertEqual((width, height), (w, h))

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'requires the complete source collection')
    def test_all_staged_sizes(self):
        # Check all staged sizes.
        expected = None

        for size, archives in self.manifest['packs'].items():

            for name, digest in archives.items():
                self.assertEqual(file_digest(presets.ROOT / gallery.PAYLOAD / size / name), digest)

            with tempfile.TemporaryDirectory(dir=self.home) as stage:
                dest = Path(stage) / 'photos'
                gallery.unpack(presets.ROOT, dest, self.manifest, size)
                relative = {file.relative_to(dest) for file in dest.glob('*/*')}
                if expected is not None:
                    self.assertEqual(relative, expected)
                expected = relative
                self.assertEqual(len(relative), 846)
                self.assertEqual(len(list((dest / 'Ubuntu').glob('Ubuntu * Calendar.png'))), 6)
