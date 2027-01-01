#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_wallpapers.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Check offline adaptation, GNOME timing and wallpaper-only Undo without desktop
#::               writes.
#:: Value:        Catch regressions in wallpapers before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_wallpapers.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Check offline adaptation, GNOME timing and wallpaper-only Undo without desktop writes.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_wallpapers.py.
Requires Python 3 and Git; PyGObject enables the GNOME parser check. Set RTD_TEST_ARCHIVES=1
for full offline rendering from a checkout. Requires Pillow.
These checks cover the shared master library and desktop playlists and use no sudo or network.
"""
from datetime import datetime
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
import wallpaper_render as renderer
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

    def test_mutter_uses_physical_primary_mode_and_rotation(self):
        def probe(argv, **kwargs):
            from unittest.mock import MagicMock
            import contextlib
            state = (1, [(('DP-2',), [('id', 1920, 1080, {'is-current': True})], {})],
                     [(0, 0, 2, 1, True, [('DP-2',)])], {})
            gio = MagicMock()
            gio.bus_get_sync.return_value.call_sync.return_value.unpack.return_value = state
            with patch.dict(sys.modules, {'gi.repository': type('Repository', (), {'Gio': gio})}), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                exec(argv[-1], {})
            return out.getvalue()
        with patch.dict(os.environ, RTD_WALLPAPER_SIZE=''), patch('os.geteuid', return_value=1000), \
                patch.object(Path, 'is_socket', return_value=True), patch('subprocess.check_output', side_effect=probe):
            self.assertEqual(gallery.display_size(), '1080x1920')

    def test_exact_display_and_extreme_aspects(self):
        from PIL import Image
        image = Image.new('RGB', (400, 200), 'blue')
        image.paste('red', (0, 0, 50, 200))
        left = renderer.fit(image, (200, 125), (0, .5))
        right = renderer.fit(image, (200, 125), (1, .5))
        self.assertEqual(left.getpixel((1, 60)), (255, 0, 0))
        self.assertEqual(right.getpixel((1, 60)), (0, 0, 255))
        for target in [(512, 144), (108, 192), (512, 256), (220, 110)]:
            self.assertEqual(renderer.fit(image, target, (.5, .5)).size, target)
        for size in ('0x0', '99999x99999', '300x-10', '../800x600'):
            with self.assertRaises(StudioError):
                renderer.dimensions(size)

    def test_offline_monitor_change_and_verified_reuse(self):
        from PIL import Image
        key = 'Travel/Test.jpg'
        source = self.home / renderer.MASTERS / key
        source.parent.mkdir(parents=True)
        Image.new('RGB', (450, 225), 'orange').save(source)
        item = {'sha256': file_digest(source)}
        data = dict(version=2, categories={'Travel': 1}, rtd={'count': 1},
                    images={key: item, 'RTD/A.jpg': dict(item, source=key)})
        (self.home / renderer.INDEX).write_text(json.dumps(data))
        picture = self.home / 'assets/wallpapers' / key
        picture.parent.mkdir(parents=True)
        picture.write_bytes(b'old display')
        (self.home / 'assets/receipt.json').write_text('{"rtd_wallpapers":{"size":"800x600"}}')
        with patch.object(presets, 'ROOT', self.home), patch('urllib.request.urlopen', side_effect=AssertionError), \
                patch.dict(os.environ, RTD_WALLPAPER_SIZE='800x600'):
            paths = [picture, self.paths[0]]
            self.assertEqual(gallery.for_display(self.studio, paths), paths)
            os.environ['RTD_WALLPAPER_SIZE'] = '240x480'
            first, personal = gallery.for_display(self.studio, paths)
            self.assertEqual(personal, self.paths[0])
            self.assertEqual(picture.read_bytes(), b'old display')
            self.assertEqual(file_digest(source), item['sha256'])
            with Image.open(first) as im:
                self.assertEqual(im.size, (240, 480))
            with patch.object(renderer, 'render', side_effect=AssertionError):
                self.assertEqual(gallery.for_display(self.studio, paths)[0], first)
            first.write_bytes(b'damaged')
            gallery.for_display(self.studio, paths)
            with Image.open(first) as im:
                self.assertEqual(im.size, (240, 480))
            source.write_bytes(b'bad master')
            with self.assertRaisesRegex(StudioError, 'master'):
                gallery.for_display(self.studio, paths)
        for bad in ['../Escape.jpg', '/absolute.jpg', 'RTD/../file.png', 'X/a.txt']:
            item['source'] = bad
            (self.home / renderer.INDEX).write_text(json.dumps(data))
            with self.assertRaises(StudioError):
                renderer.catalog(self.home)

    def test_catalog_uses_shared_masters_and_stable_names(self):
        data = renderer.catalog(presets.ROOT)
        self.assertEqual(sum(data['categories'].values()), 846)
        self.assertEqual(len(data['images']), 933)
        self.assertEqual(len({entry['sha256'] for entry in data['images'].values()}), 919)
        self.assertTrue({'RTD/Redmond.png', 'RTD/MojaveDay.jpg', 'RTD/MojaveNight.jpg'} <= data['images'].keys())
        self.assertEqual(len(gallery.pictures(gallery.rtd_directory())), 87)
        groups = gallery.collections()
        for category, count in data['categories'].items():
            self.assertEqual(len(groups[category]), count)
        with patch.dict(os.environ, RTD_WALLPAPER_SIZE='1080x1920'):
            self.assertEqual(gallery.display_size(), '1080x1920')

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'requires the complete source collection')
    def test_all_offline_masters_render_at_arbitrary_size(self):
        from PIL import Image
        data = renderer.catalog(presets.ROOT)
        targets = {key: self.home / 'rendered' / key for key in data['images']}
        records = renderer.prepare(presets.ROOT, data['images'], '1024x577', targets)
        for key, path in targets.items():
            self.assertEqual(file_digest(path), records[key]['sha256'])
            with Image.open(path) as image:
                self.assertEqual(image.size, (1024, 577), key)
                image.verify()
