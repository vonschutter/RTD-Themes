"""Preset coverage without session-bus access, elevation or online builds."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gnome_extensions as ext
import presets
from studio import Studio, StudioError, WM, INTERFACE, BACKGROUND


class Settings:
    def __init__(self):
        self.values = {(ext.SHELL, 'enabled-extensions'): "['other', 'ubuntu-dock@ubuntu.com']",
                       (ext.SHELL, 'disabled-extensions'): '@as []',
                       (ext.SHELL, 'disable-user-extensions'): 'false'}

    def has(self, schema, key):
        return True

    def get(self, schema, key):
        return self.values.get((schema, key), "'original'")

    def check(self, *args):
        pass

    def set(self, schema, key, value):
        self.values[schema, key] = value


class Presets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / 'data'),
                         XDG_STATE_HOME=str(home / 'state'), XDG_CONFIG_HOME=str(home / 'config'))
        env.start()
        self.addCleanup(env.stop)
        self.settings = Settings()
        self.studio = Studio(settings=self.settings)
        self.css = self.studio.config / 'gtk-4.0/gtk.css'
        self.css.parent.mkdir(parents=True)
        self.css.write_text('/* independent styling */')
        # Icon search paths are cached per process; test the actual generated files instead.
        mock = patch('shortcut_icons.install_fallbacks')
        mock.start()
        self.addCleanup(mock.stop)

    def test_all_plus_themes_are_layout_neutral_and_reversible(self):
        items = presets.plus_themes()
        self.assertEqual(len({item['wallpaper'] for item in items}), 18)
        with patch.object(ext, 'ensure', side_effect=AssertionError('unexpected extension setup')):
            for item in items:
                with self.subTest(preset=item['id']):
                    self.settings.values.clear()
                    presets.apply(self.studio, 'plus', item['id'])
                    self.assertTrue(all(schema in (INTERFACE, BACKGROUND) for schema, _ in self.settings.values))
                    self.assertNotIn((INTERFACE, 'color-scheme'), self.settings.values)
                    self.assertNotIn((INTERFACE, 'gtk-theme'), self.settings.values)
                    self.assertEqual(self.settings.get(INTERFACE, 'accent-color'), repr(item['accent']))
                    self.assertIn(item['wallpaper'], self.settings.get(BACKGROUND, 'picture-uri'))
                    folder = self.studio.data / 'icons' / ('RTD-Plus-' + item['id']) / 'places/folder.svg'
                    self.assertIn(item['color'], folder.read_text())
                    self.assertIn(item['color'], self.css.read_text())
                    self.studio.recover(True)
                    self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_no_native_accent_or_matching_cursor(self):
        with patch.object(self.settings, 'has', return_value=False), patch.object(presets, 'pointer', return_value=None):
            message = presets.apply(self.studio, 'plus', 'jazz')
        self.assertIn('no native accent', message)
        self.assertNotIn((INTERFACE, 'cursor-theme'), self.settings.values)
        self.assertIn('#167e84', self.css.read_text())

    def test_palette_switch_and_reset_preserve_original_css(self):
        presets.apply(self.studio, 'plus', 'jazz')
        presets.apply(self.studio, 'plus', 'garfield')
        self.assertEqual(self.css.read_text().count('/* RTD Plus! highlight */'), 1)
        self.assertNotIn('#167e84', self.css.read_text())
        self.studio.clear_gtk4()
        self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_all_os_layouts_and_undo(self):
        items = presets.os_looks()
        self.assertEqual(len(items), 6)
        for item in items:
            with self.subTest(preset=item['id']), patch.object(ext, 'ensure') as ensure, \
                    patch.object(ext, 'status', return_value=''), patch.object(self.studio, 'install', side_effect=AssertionError):
                for folder, filename in [('themes', 'gtk-4.0/gtk.css'), ('themes', 'gnome-shell/gnome-shell.css'),
                                         ('icons', 'index.theme')]:
                    path = self.studio.data / folder / item['gtk' if folder == 'themes' else 'icons'] / filename
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
                presets.apply(self.studio, 'os', item['id'])
                mac = item['layout'] == 'dock'
                ensure.assert_called_once_with(self.studio.data, [ext.USER_THEMES, ext.DOCK if mac else ext.PANEL])
                self.assertEqual(self.settings.get(INTERFACE, 'gtk-theme'), repr(item['gtk']))
                self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), repr(item['icons']))
                self.assertIn('other', self.settings.get(ext.SHELL, 'enabled-extensions'))
                self.assertNotIn(ext.UBUNTU_DOCK, self.settings.get(ext.SHELL, 'enabled-extensions'))
                self.assertEqual(self.settings.get(WM, 'button-layout').startswith("'close"), mac)
                self.studio.recover(True)
                self.assertIn(ext.UBUNTU_DOCK, self.settings.get(ext.SHELL, 'enabled-extensions'))
                self.assertEqual(self.settings.get(WM, 'button-layout'), "'original'")
                self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_unknown_preset_never_installs(self):
        with patch.object(self.studio, 'install', side_effect=AssertionError):
            with self.assertRaises(StudioError):
                presets.apply(self.studio, 'os', '../../bad')
