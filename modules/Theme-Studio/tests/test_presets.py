"""Test reversible desktop changes without elevation or online builds.
Run python3 -m unittest discover -s tests -p test_presets.py with PyGObject;
temporary homes and mock settings keep the host desktop unchanged.
"""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gnome_extensions as ext
import presets
from studio import Studio, StudioError, WM, INTERFACE, BACKGROUND, SHELL


class Settings:
    def __init__(self):
        self.values = {(ext.SHELL, 'enabled-extensions'): "['other', 'ubuntu-dock@ubuntu.com']",
                       (ext.SHELL, 'disabled-extensions'): '@as []',
                       (ext.SHELL, 'disable-user-extensions'): 'false'}

    def has(self, schema, key):
        return True

    def get(self, schema, key):
        return self.values.get((schema, key), "'original'")

    def default(self, schema, key):
        return "'default'"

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

    def test_opt_in_shell_and_widgets_undo(self):
        gtk3 = self.studio.config / 'gtk-3.0/gtk.css'
        gtk3.parent.mkdir()
        gtk3.write_text('/* personal */')
        with patch.object(ext, 'ensure') as ensure, patch.object(ext, 'status', return_value=''):
            presets.apply(self.studio, 'plus', 'jazz', tint_shell=True)
            ensure.assert_called_once_with(self.studio.data, [ext.USER_THEMES])
            self.assertIn('#167e84', gtk3.read_text())
            self.assertEqual(self.settings.get(SHELL, 'name'), "'RTD-Plus-jazz'")
            self.studio.recover(True)
            self.assertEqual(self.settings.get(SHELL, 'name'), "'original'")
            self.assertEqual(gtk3.read_text(), '/* personal */')

    def test_reinstall_rolls_back_copy_failure(self):
        self.studio.install('dracula')
        receipt = self.studio.registry()
        target = Path(receipt['dracula']['paths'][0])
        (target / 'local').touch()
        with patch('studio.copy_assets', side_effect=OSError('full')):
            with self.assertRaises(OSError):
                self.studio.install('dracula', reinstall=True)
        self.assertTrue((target / 'local').exists())
        self.assertEqual(receipt, self.studio.registry())
        self.studio.install('dracula', reinstall=True)
        self.assertFalse((target / 'local').exists())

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
                layout = [ext.DOCK] if mac else [ext.PANEL, ext.APPS_MENU]
                ensure.assert_called_once_with(self.studio.data, [ext.USER_THEMES, *layout])
                self.assertEqual(self.settings.get(INTERFACE, 'gtk-theme'), repr(item['gtk']))
                self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), repr(item['icons']))
                self.assertEqual(self.settings.get(ext.SHELL, 'enabled-extensions'),
                                 repr(['other', *layout, ext.USER_THEMES]))
                self.assertEqual(self.settings.get(WM, 'button-layout').startswith("'close"), mac)
                self.studio.recover(True)
                self.assertIn(ext.UBUNTU_DOCK, self.settings.get(ext.SHELL, 'enabled-extensions'))
                self.assertEqual(self.settings.get(WM, 'button-layout'), "'original'")
                self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_mac_to_community_look_restores_layout_across_processes(self):
        dock = 'org.gnome.shell.extensions.dash-to-dock'
        self.settings.values[dock, 'dock-position'] = "'LEFT'"
        self.settings.values[INTERFACE, 'cursor-theme'] = "'custom'"
        studio = self.studio
        for name in ('WhiteSur-Dark', 'Orchis-Light'):
            for asset in ('gtk-4.0/gtk.css', 'gnome-shell/gnome-shell.css'):
                path = studio.data / 'themes' / name / asset
                path.parent.mkdir(parents=True)
                path.touch()
        for name in ('WhiteSur-dark', 'Tela'):
            path = studio.data / 'icons' / name
            path.mkdir(parents=True)
            (path / 'index.theme').touch()
        registry = {'orchis': {'paths': ['Orchis-Light']}, 'tela': {'paths': ['Tela']}}
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''), \
                patch.object(Studio, 'install'), patch.object(Studio, 'registry', return_value=registry):
            presets.apply(studio, 'os', 'mac-dark')
            self.assertEqual(self.settings.get(dock, 'dock-position'), "'BOTTOM'")
            self.assertEqual(self.settings.get(WM, 'button-layout'), "'close,minimize,maximize:'")
            self.settings.values[ext.SHELL, 'enabled-extensions'] = repr([ext.DOCK, 'new@example', ext.USER_THEMES])
            studio = Studio(settings=self.settings)
            studio.apply_look('aurora-light')
            self.assertEqual(self.settings.get(WM, 'button-layout'), "':minimize,maximize,close'")
            self.assertEqual(self.settings.get(INTERFACE, 'cursor-theme'), "'default'")
            self.assertEqual(self.settings.get(dock, 'dock-position'), "'LEFT'")
            enabled = self.settings.get(ext.SHELL, 'enabled-extensions')
            self.assertEqual(enabled, repr(['new@example', ext.UBUNTU_DOCK, ext.USER_THEMES]))
            studio.recover(True)
            self.assertEqual(self.settings.get(dock, 'dock-position'), "'BOTTOM'")
            self.assertEqual(self.settings.get(WM, 'button-layout'), "'close,minimize,maximize:'")
            studio.apply_look('aurora-light')
            self.assertEqual(self.settings.get(dock, 'dock-position'), "'LEFT'")

    def test_shell_reapply_refreshes_stale_stylesheet_and_undo_restores_order(self):
        css = self.studio.data / 'themes/Orchis-Dark/gnome-shell/gnome-shell.css'
        css.parent.mkdir(parents=True)
        css.touch()
        original = ['first', ext.USER_THEMES, 'second', ext.DOCK]
        self.settings.values[ext.SHELL, 'enabled-extensions'] = repr(original)
        self.settings.values[SHELL, 'name'] = "'Orchis-Dark'"
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''), \
                patch.object(self.settings, 'set', wraps=self.settings.set) as writes:
            self.studio.apply(shell='Orchis-Dark')
            writes.assert_has_calls([call(SHELL, 'name', "''"), call(SHELL, 'name', "'Orchis-Dark'")])
        self.assertEqual(self.settings.get(ext.SHELL, 'enabled-extensions'),
                         repr(['first', 'second', ext.DOCK, ext.USER_THEMES]))
        self.studio.recover(True)
        self.assertEqual(self.settings.get(ext.SHELL, 'enabled-extensions'), repr(original))
        self.assertEqual(self.settings.get(SHELL, 'name'), "'Orchis-Dark'")

    def test_shell_controllers_stop_before_the_theme_write_and_undo_restores_both(self):
        css = self.studio.data / 'themes/Orchis-Dark/gnome-shell/gnome-shell.css'
        css.parent.mkdir(parents=True)
        css.touch()
        enabled = (ext.SHELL, 'enabled-extensions')
        self.settings.values[enabled] = repr(['other', *ext.THEME_CONTROLLERS, ext.DOCK, ext.USER_THEMES])
        self.settings.values[SHELL, 'name'] = "'Fluent-round-teal-Dark'"
        before = self.settings.values.copy()

        def finish_disable(controllers):
            self.assertEqual(controllers, list(ext.THEME_CONTROLLERS))
            self.assertEqual(self.settings.values[enabled], repr(['other', ext.DOCK, ext.USER_THEMES]))
            # Accent user theme resets the setting in its disable callback.
            self.settings.set(SHELL, 'name', "'Adwaita'")

        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''), \
                patch.object(ext.requirements, 'confirm', return_value=True) as confirm, \
                patch.object(ext, 'wait_for_controllers', side_effect=finish_disable) as wait:
            self.studio.apply(shell='Orchis-Dark')
            wait.assert_called_once()
            confirm.assert_called_once()
            for name in ext.THEME_CONTROLLERS.values():
                self.assertIn(name, confirm.call_args.args[0])
            self.assertEqual(self.settings.get(SHELL, 'name'), "'Orchis-Dark'")
            self.studio.recover(True)
        self.assertEqual(self.settings.values, before)

    def test_declining_controller_change_preserves_theme_and_extensions(self):
        css = self.studio.data / 'themes/Orchis-Dark/gnome-shell/gnome-shell.css'
        css.parent.mkdir(parents=True)
        css.touch()
        self.settings.values[ext.SHELL, 'enabled-extensions'] = repr(list(ext.THEME_CONTROLLERS))
        before = self.settings.values.copy()
        with patch.object(ext.requirements, 'confirm', return_value=False), \
                patch.object(ext, 'ensure', side_effect=AssertionError):
            with self.assertRaises(ext.requirements.Cancelled):
                self.studio.apply(shell='Orchis-Dark')
        self.assertEqual(self.settings.values, before)
        self.assertFalse((self.studio.state / 'last.json').exists())

    def test_layout_only_preserves_other_theme_controllers(self):
        self.settings.values[ext.SHELL, 'enabled-extensions'] = repr(list(ext.THEME_CONTROLLERS))
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''), \
                patch.object(ext.requirements, 'confirm', side_effect=AssertionError):
            self.studio.apply(layout='panel')
        self.assertEqual(ext.theme_conflicts(self.settings), list(ext.THEME_CONTROLLERS))
        self.settings.values[ext.SHELL, 'disabled-extensions'] = repr(list(ext.THEME_CONTROLLERS))
        self.assertEqual(ext.theme_conflicts(self.settings), [])

    def test_failed_shell_refresh_restores_the_original_name(self):
        self.settings.values[SHELL, 'name'] = "'Orchis-Dark'"
        write = self.settings.set
        failures = [False, True, False]

        def fail_second_write(schema, key, value):
            if failures.pop(0):
                raise StudioError('Interrupted reload')
            write(schema, key, value)

        with patch.object(self.settings, 'set', side_effect=fail_second_write):
            with self.assertRaisesRegex(StudioError, 'rolled back'):
                self.studio.transaction([(SHELL, 'name', "'Orchis-Dark'")])
        self.assertEqual(self.settings.get(SHELL, 'name'), "'Orchis-Dark'")

    def test_compact_css_is_scoped_and_reversible(self):
        css3 = self.studio.config / 'gtk-3.0/gtk.css'
        css3.parent.mkdir()
        css3.write_bytes(b'/* user CSS */\r\n')
        style = self.studio.data / 'themes/Windows-95/gtk-4.0/gtk.css'
        style.parent.mkdir(parents=True)
        style.touch()
        self.studio.apply(gtk='Windows-95')
        self.assertIn('min-height: 22px', self.css.read_text())
        self.assertIn('min-height: 22px', css3.read_text())
        presets.apply(self.studio, 'plus', 'jazz')
        self.assertIn('min-height: 22px', self.css.read_text())
        self.studio.apply(gtk='Adwaita', complete=True)
        self.assertEqual(self.css.read_text(), '/* independent styling */')
        self.assertEqual(css3.read_bytes(), b'/* user CSS */\r\n')
        self.studio.recover(True)
        self.assertIn('min-height: 22px', css3.read_text())
        self.assertIn('min-height: 22px', self.css.read_text())
        self.assertIn('#167e84', self.css.read_text())

    def test_explicit_reset_does_not_restore_stale_css_or_gtk_preferences(self):
        for version in ('gtk-3.0', 'gtk-4.0'):
            root = self.studio.config / version
            root.mkdir(exist_ok=True)
            (root / 'gtk.css').write_text('headerbar { min-height: 22px; background: #222; }')
            (root / 'gtk-dark.css').write_text('window { color: white; }')
            (root / 'bookmarks').write_text('file:///example')
            (root / 'settings.ini').write_bytes(
                b'[Settings]\r\n# Keep me\r\ngtk-theme-name = Yaru-dark\r\ngtk-icon-theme-name=RTD-Plus-jazz\r\n'
                b'gtk-application-prefer-dark-theme=1\r\ngtk-enable-animations=false\r\n[Other]\r\ngtk-theme-name=test\r\n')
        theme = self.studio.data / 'themes/Windows-95/gtk-4.0/gtk.css'
        theme.parent.mkdir(parents=True)
        theme.touch()
        self.studio.apply(gtk='Windows-95', mode='dark')
        presets.apply(self.studio, 'plus', 'jazz')
        before = {p: p.read_bytes() for p in self.studio.config.glob('gtk-*/*')}
        original = self.studio.gtk4_baseline() / 'gtk-4.0/gtk.css'
        self.assertIn('headerbar', original.read_text())
        self.studio.reset()
        for version in ('gtk-3.0', 'gtk-4.0'):
            root = self.studio.config / version
            self.assertFalse((root / 'gtk.css').exists())
            self.assertFalse((root / 'gtk-dark.css').exists())
            self.assertEqual((root / 'bookmarks').read_text(), 'file:///example')
            self.assertEqual((root / 'settings.ini').read_bytes(),
                             b'[Settings]\r\n# Keep me\r\ngtk-enable-animations=false\r\n[Other]\r\ngtk-theme-name=test\r\n')
        self.assertFalse(original.exists())
        Studio(settings=self.settings).recover(True)
        self.assertEqual(before, {p: p.read_bytes() for p in self.studio.config.glob('gtk-*/*')})
        self.assertIn('headerbar', original.read_text())

    def test_reset_stays_clean_after_another_look(self):
        theme = self.studio.data / 'themes/Windows-95/gtk-4.0/gtk.css'
        theme.parent.mkdir(parents=True)
        theme.touch()
        self.studio.apply(gtk='Windows-95')
        self.studio.reset()
        self.studio.apply(gtk='Windows-95')
        self.studio.apply(gtk='Adwaita', complete=True)
        self.assertFalse(self.css.exists())

    def test_ubuntu_reset_unlinks_css_without_editing_its_target(self):
        source = self.studio.home / 'my-style.css'
        source.write_text('window { background: black; }')
        self.css.unlink()
        self.css.symlink_to(source)
        with patch.object(self.studio, 'installed', return_value={'gtk': {'Yaru': ''}, 'icons': {'Yaru': ''}}):
            self.studio.reset(True)
        self.assertFalse(self.css.is_symlink())
        self.assertEqual(source.read_text(), 'window { background: black; }')
        self.assertEqual(self.settings.get(INTERFACE, 'gtk-theme'), "'Yaru'")
        self.studio.recover(True)
        self.assertEqual(self.css.readlink(), source)

    def test_failed_reset_restores_css_settings_and_old_baselines(self):
        ini = self.css.with_name('settings.ini')
        ini.write_text('[Settings]\ngtk-application-prefer-dark-theme=1\n')
        for path in self.studio.gtk4_baselines():
            path.mkdir(parents=True)
            (path / 'marker').touch()
        write = self.settings.set

        def fail_once(schema, key, value):
            if key == 'icon-theme' and value == "'default'":
                raise StudioError('Cannot write icons')
            write(schema, key, value)

        with patch.object(self.settings, 'set', side_effect=fail_once):
            with self.assertRaisesRegex(StudioError, 'rolled back'):
                self.studio.reset()
        self.assertEqual(self.css.read_text(), '/* independent styling */')
        self.assertIn('prefer-dark-theme=1', ini.read_text())
        self.assertTrue(all((p / 'marker').exists() for p in self.studio.gtk4_baselines()))
        self.assertFalse((self.studio.state / 'pending.json').exists())

    def test_files_quit_checks_session_instead_of_exit_status(self):
        from studio_gtk import quit_files
        from gi.repository import Gio, GLib
        with patch.object(Gio, 'bus_get_sync') as connect, patch('studio_gtk.subprocess.run') as run:
            query = connect.return_value.call_sync
            query.return_value = GLib.Variant('(b)', (False,))
            self.assertTrue(quit_files('/test/nautilus'))
            run.assert_not_called()
            query.side_effect = [GLib.Variant('(b)', (True,)), GLib.Variant('(b)', (False,))]
            run.return_value.returncode = 255
            self.assertTrue(quit_files('/test/nautilus'))
            run.assert_called_once_with(['/test/nautilus', '--quit'], check=False, timeout=10)
            query.side_effect = GLib.Error('connection lost')
            self.assertFalse(quit_files('/test/nautilus'))

    def test_partial_selection_skips_layout_and_gtk(self):
        self.settings.values[WM, 'button-layout'] = "'close,minimize,maximize:'"
        self.studio.apply(mode='dark')
        self.assertEqual(self.settings.get(WM, 'button-layout'), "'close,minimize,maximize:'")
        self.assertFalse(self.studio.layout_file().exists())
        self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_unknown_preset_never_installs(self):
        with patch.object(self.studio, 'install', side_effect=AssertionError):
            with self.assertRaises(StudioError):
                presets.apply(self.studio, 'os', '../../bad')

    def test_upgrade_from_previous_os_snapshot(self):
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''):
            self.studio.transaction([(WM, 'button-layout', "'close,minimize,maximize:'"),
                                     ('org.gnome.shell.extensions.dash-to-dock', 'dock-fixed', 'true'),
                                     (ext.SHELL, 'enabled-extensions', repr(['other', ext.DOCK]))])
            self.studio.apply(gtk='Adwaita', complete=True)
            self.assertEqual(self.settings.get(WM, 'button-layout'), "':minimize,maximize,close'")
            self.assertIn(ext.UBUNTU_DOCK, self.settings.get(ext.SHELL, 'enabled-extensions'))
            self.assertNotIn(ext.DOCK, self.settings.get(ext.SHELL, 'enabled-extensions'))

    def test_overview_merge_and_reset_keep_custom_categories(self):
        # Gio caches the backend on first use: isolate the entire process.
        import subprocess
        code = """
from studio import Studio
from desktop import CATEGORIES
s = Studio()
schema = 'org.gnome.desktop.app-folders'
if not s.settings.has(schema, 'folder-children'):
    raise SystemExit(77)
grid = s.settings.setting(schema)
grid.set_strv('folder-children', ['personal', 'games'])
def folder(name):
    return s.settings.Gio.Settings.new_with_path(
        schema + '.folder', f'/org/gnome/desktop/app-folders/folders/{name}/')
games = folder('games')
games.set_string('name', 'Custom games')
games.set_strv('categories', ['MyGames'])
s.apply(gtk='Adwaita', complete=True)
s.reset()
s.recover(True)
children = grid.get_strv('folder-children')
assert children[:2] == ['personal', 'games']
assert set(CATEGORIES) <= set(children) and len(children) == len(set(children))
assert games.get_string('name') == 'Custom games'
assert games.get_strv('categories') == ['MyGames']
assert 'X-RTD' in folder('RTD').get_strv('categories')
"""
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=Path(__file__).resolve().parents[1],
                                env=dict(os.environ, GSETTINGS_BACKEND='memory', DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent'),
                                capture_output=True, text=True)
        if result.returncode == 77:
            self.skipTest('GNOME app-folder schemas unavailable')
        self.assertEqual(result.returncode, 0, result.stderr)
