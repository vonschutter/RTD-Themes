"""Check selective staging, GNOME timing and wallpaper-only Undo without desktop writes.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_wallpapers.py.
Requires Python 3; PyGObject enables the GNOME parser check. Set RTD_TEST_ARCHIVES=1
for complete offline 7-Zip verification from a full checkout. Uses no sudo or network.
"""
from datetime import datetime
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
        sizes = self.manifest['packs']
        self.assertEqual(len(sizes), 10)
        self.assertEqual(sum(self.manifest['categories'].values()), 846)
        for size in sizes:
            self.assertEqual(gallery.nearest(size, sizes), size)
        for size, expected in [('1080x1920', '1920x1080'), ('2077x1261', '1920x1200'),
                               ('5120x1440', '3440x1440'), ('1366x768', '1920x1080')]:
            self.assertEqual(gallery.nearest(size, sizes), expected)
        with patch.dict(os.environ, RTD_WALLPAPER_SIZE='2560x1600'):
            self.assertEqual(gallery.display_size(), '2560x1600')

    def test_loop_escapes_paths_and_includes_fade_in_interval(self):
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
        self.assertEqual(sum(float(n.text) for n in root.findall('*/duration')), 86400)

    def test_native_parser(self):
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
        initial = self.settings.values.copy()
        for paths in ([], [self.home / 'gone.png'], [self.home / 'untrusted.xml']):
            with self.assertRaises(StudioError):
                gallery.apply(self.studio, paths)
        with self.assertRaises(StudioError):
            gallery.apply(self.studio, self.paths, minutes=0)
        self.assertEqual(self.settings.values, initial)

    def test_wrong_digest_aborts_before_extraction(self):
        size = '1920x1080'
        folder = self.home / gallery.PAYLOAD / size
        folder.mkdir(parents=True)
        for name in self.manifest['packs'][size]:
            (folder / name).write_bytes(b'corrupt')
        with self.assertRaisesRegex(StudioError, 'Unexpected contents'):
            gallery.unpack(self.home, self.home / 'gallery', self.manifest, size)

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'requires the complete source collection')
    def test_all_staged_sizes(self):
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
