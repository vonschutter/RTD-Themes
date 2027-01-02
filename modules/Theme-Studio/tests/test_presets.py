#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_presets.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Test clean Look transitions, rollback, OS layouts and independent Plus! choices
#::               without elevation or online builds.
#:: Value:        Catch regressions in preset handling before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_presets.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Test clean Look transitions, rollback, OS layouts and independent Plus! choices without elevation or online builds.
Run python3 -m unittest discover -s tests -p test_presets.py with PyGObject;
temporary homes and mock settings keep the host desktop unchanged.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gnome_extensions as ext
import presets
import sound_themes as audio
from studio import Studio, StudioError, WM, INTERFACE, BACKGROUND, SHELL, PANEL_ICON, quote, looks


class Settings:
    def __init__(self):
        # Store fixture preferences independently of the desktop.
        self.values = {(ext.SHELL, 'enabled-extensions'): "['other', 'ubuntu-dock@ubuntu.com']",
                       (ext.SHELL, 'disabled-extensions'): '@as []',
                       (ext.SHELL, 'disable-user-extensions'): 'false'}

    def has(self, schema, key):
        # Report whether a simulated setting exists.
        return True

    def get(self, schema, key):
        # Read a simulated preference.
        return self.values.get((schema, key), "'original'")

    def default(self, schema, key):
        # Return the fixture’s default setting.
        return "'default'"

    def check(self, *args):
        # Validate the proposed test setting.
        pass

    def set(self, schema, key, value):
        # Record a preference change in memory.
        self.values[schema, key] = value


class Presets(unittest.TestCase):
    def setUp(self):
        # Prepare the user directories and preset fixtures.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / 'data'),
                         XDG_STATE_HOME=str(home / 'state'), XDG_CONFIG_HOME=str(home / 'config'))
        env.start()
        self.addCleanup(env.stop)
        self.settings = Settings()
        self.studio = Studio(settings=self.settings)
        player = patch.object(audio, 'players', return_value=['fixture'])
        player.start()
        self.addCleanup(player.stop)
        self.css = self.studio.config / 'gtk-4.0/gtk.css'
        self.css.parent.mkdir(parents=True)
        self.css.write_text('/* independent styling */')
        # Icon search paths are cached per process; test the actual generated files instead.
        mock = patch('shortcut_icons.install_fallbacks')
        mock.start()
        self.addCleanup(mock.stop)

    def test_moved_artwork_repairs_active_undo_and_saved_look_without_touching_custom_paths(self):
        # Check moved artwork repairs active undo and saved look without touching custom
        # paths.
        root = self.studio.home / 'opt/rtd/themes'
        old = root.parent / 'modules/Theme-Studio/Media_files'
        media = root / 'modules/Theme-Studio/Media_files'
        (media / 'plus98').mkdir(parents=True)

        for name in ('classic-light.svg', 'plus98/avengers.jpg', 'start-light.svg'):
            (media / name).touch()

        light, dark = (BACKGROUND, 'picture-uri'), (BACKGROUND, 'picture-uri-dark')
        old_icon = quote(str(old / 'start-light.svg'))
        new_icon = quote(str(media / 'start-light.svg'))
        with patch.object(presets, 'ROOT', root), patch.object(presets, 'MEDIA', media):
            self.settings.values.update({light: quote((old / 'classic-light.svg').as_uri()),
                                         dark: quote((old / 'plus98/avengers.jpg').as_uri()),
                                         PANEL_ICON: old_icon})
            folder = self.studio.snapshot([(*key, '') for key in (light, dark, PANEL_ICON)], include_gtk4=False)
            original = (folder / 'snapshot.json').read_bytes()
            pointer = self.studio.state / 'last.json'
            pointer.write_text(json.dumps({'snapshot': folder.name}))
            self.studio.migrate_media()
            self.assertEqual(self.settings.get(*light), quote((media / 'classic-light.svg').as_uri()))
            self.assertEqual(self.settings.get(*dark), quote((media / 'plus98/avengers.jpg').as_uri()))
            self.assertEqual(self.settings.get(*PANEL_ICON), new_icon)
            expected = self.settings.values.copy()
            self.settings.values.update({light: "'file:///home/user/custom.jpg'",
                                         dark: quote((old / 'plus98/jazz.jpg').as_uri())})
            with patch.object(self.settings, 'set', side_effect=AssertionError):
                self.studio.migrate_media()
            self.studio.recover(undo=True)
            self.assertEqual(self.settings.values, expected)
            self.assertEqual((folder / 'snapshot.json').read_bytes(), original)
            self.studio.assets.mkdir(parents=True)
            saved = {'settings': {'wallpaper': str(old / 'plus98/avengers.jpg')}}
            (self.studio.assets / 'looks.json').write_text(json.dumps({'mine': saved}))
            with patch.object(self.studio, 'apply') as apply:
                self.studio.apply_look('mine')
                apply.assert_called_once_with(complete=True, wallpaper=str(media / 'plus98/avengers.jpg'))

    def test_failed_registry_write_restores_every_removed_variant(self):
        # Check failed registry write restores every removed variant.
        paths = [self.studio.data / 'themes' / name for name in ('Light', 'Dark')]

        for path in paths:
            path.mkdir(parents=True)
            (path / 'art').write_text('kept')

        registry = {'family': {'paths': list(map(str, paths))}}
        with patch.object(self.studio, 'registry', return_value=registry), \
                patch('studio.atomic_json', side_effect=OSError('full disk')), self.assertRaises(OSError):
            self.studio.uninstall('family')
        self.assertTrue(all((p / 'art').read_text() == 'kept' for p in paths))

    def test_all_plus_themes_are_layout_neutral_and_reversible(self):
        # Check all plus themes are layout neutral and reversible.
        items = presets.plus_themes()
        self.assertEqual(len({item['wallpaper'] for item in items}), 19)
        with patch.object(ext, 'ensure', side_effect=AssertionError('unexpected extension setup')):

            for item in items:
                with self.subTest(preset=item['id']):
                    self.settings.values.clear()
                    presets.apply(self.studio, 'plus', item['id'])
                    self.assertTrue(all(schema in (INTERFACE, BACKGROUND, audio.SCHEMA)
                                        for schema, _ in self.settings.values))
                    self.assertEqual(audio.active(self.studio)[0], item['sounds'])
                    self.assertTrue(audio.login_entry(self.studio).exists())
                    self.assertEqual(self.settings.get(audio.SCHEMA, 'input-feedback-sounds'), 'true')
                    self.assertNotIn((INTERFACE, 'color-scheme'), self.settings.values)
                    self.assertNotIn((INTERFACE, 'gtk-theme'), self.settings.values)
                    self.assertEqual(self.settings.get(INTERFACE, 'accent-color'), repr(item['accent']))
                    self.assertIn(item['wallpaper'], self.settings.get(BACKGROUND, 'picture-uri'))
                    folder = self.studio.data / 'icons' / ('RTD-Plus-Win11-' + item['id']) / 'places/folder.svg'
                    self.assertEqual(presets.folder_svg(item), folder.read_text())
                    self.assertIn(item['color'], folder.read_text())
                    self.assertEqual(folder.with_name('user-desktop.svg').read_bytes(),
                                     folder.with_name('folder-desktop.svg').read_bytes())
                    self.assertIn(item['color'], self.css.read_text())
                    self.studio.recover(True)
                    self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_reapply_world_traveler_repairs_desktop_and_keeps_custom_icons(self):
        # Check reapply world traveler repairs desktop and keeps custom icons.
        item = next(i for i in presets.plus_themes() if i['id'] == 'world-traveler')
        self.assertEqual(item['tint'], item['color'])
        name = presets.palette_icons(self.studio, item)
        places = self.studio.data / 'icons' / name / 'places'
        desktop = places / 'user-desktop.svg'
        desktop.unlink()  # Repair the actual GIO name, not just its alias.
        custom = places / 'folder-documents.svg'
        custom.write_text('personal artwork')
        old_shell = self.studio.data / 'themes/RTD-Plus-Tint-world-traveler/gnome-shell/gnome-shell.css'
        old_shell.parent.mkdir(parents=True)
        old_shell.write_text('previous shell')
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''):
            presets.apply(self.studio, 'plus', item['id'], colors='tint', tint_shell=True)
        self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), repr(name))
        self.assertEqual(desktop.read_bytes(), (places / 'folder-desktop.svg').read_bytes())
        self.assertIn('#157468', desktop.read_text())
        self.assertIn('alpha(#157468, 0.08)', self.css.read_text())
        self.assertIn('alpha(#157468, 0.04)', self.css.read_text())
        self.assertEqual(custom.read_text(), 'personal artwork')
        self.assertEqual(old_shell.read_text(), 'previous shell')
        self.assertIn('262d30', self.settings.get(SHELL, 'name'))

    def test_win11_icons_preserve_old_palette_and_resolve_application_icons(self):
        # Check win11 icons preserve old palette and resolve application icons.
        import subprocess
        old = 'RTD-Plus-world-traveler'
        self.settings.values[INTERFACE, 'icon-theme'] = repr(old)
        previous = self.studio.data / 'icons' / old / 'places/folder.svg'
        previous.parent.mkdir(parents=True)
        previous.write_text('personal artwork')
        presets.apply(self.studio, 'plus', 'world-traveler', parts={'icons'})
        theme = 'RTD-Plus-Win11-world-traveler'
        self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), repr(theme))
        root = self.studio.data / 'icons' / theme
        self.assertIn('Windows-11-Icons,Adwaita,hicolor', (root / 'index.theme').read_text())
        self.assertIn('linearGradient', (root / 'places/folder.svg').read_text())

        for icon in ('org.gnome.Nautilus', 'computer', 'network-workgroup'):
            self.assertIn('#157468', (root / 'places' / (icon + '.svg')).read_text())

        for name in ('user-desktop', 'folder-documents', 'folder-pictures', 'folder-download',
                     'folder-music', 'folder-videos', 'folder-templates', 'folder-publicshare'):
            svg = (root / 'places' / (name + '.svg')).read_text()
            self.assertIn('#157468', svg)
            self.assertNotEqual(svg, (root / 'places/folder.svg').read_text())

        code = """
import gi, sys
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk
theme = Gtk.IconTheme.new()
theme.set_theme_name(sys.argv[1])
for icon in ('user-desktop', 'folder-videos', 'inode-directory', 'org.gnome.Nautilus', 'computer', 'firefox'):
    path = theme.lookup_icon(icon, None, 96, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags(0)).get_file().get_path()
    expected = 'Windows-11-Icons' if icon == 'firefox' else sys.argv[1]
    assert expected in path, (icon, path)
"""
        subprocess.run([sys.executable, '-B', '-c', code, theme], check=True)
        self.studio.recover(True)
        self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), repr(old))
        self.assertEqual(previous.read_text(), 'personal artwork')

    def test_win11_checkout_deploys_missing_base_from_verified_pack(self):
        # Check win11 checkout deploys missing base from verified pack.
        from theme_archives import Library
        original = self.studio.installed

        def no_system_icons():
            # Hide system icons from the resolver.
            inv = original()
            inv['icons'] = {name: path for name, path in inv['icons'].items()
                            if Path(path).is_relative_to(self.studio.data)}
            return inv

        with patch.object(self.studio, 'installed', side_effect=no_system_icons):
            item = presets.plus_themes()[0]
            self.assertIsNone(presets.installed_win11(no_system_icons()['icons']))
            self.assertIn('Windows-11-Icons', self.studio.install('win11'))
            name = presets.palette_icons(self.studio, item)
            base = self.studio.data / 'icons/Windows-11-Icons'
            self.assertEqual((base / 'places/48/folder.svg').read_bytes(), presets.WIN11_SAMPLE.read_bytes())
            with patch.object(Library, 'unpack', side_effect=AssertionError('unexpected second unpack')):
                with patch.object(presets, 'win11_base', wraps=presets.win11_base) as resolve:
                    self.studio.install('win11', 'all-colors')
                    resolve.assert_called_once()

                for palette in presets.plus_themes():
                    self.assertTrue((base.parent / ('RTD-Plus-Win11-' + palette['id']) / 'index.theme').is_file())

                self.assertEqual(presets.palette_icons(self.studio, item), name)
                with patch.object(self.studio, 'installed', return_value={'icons': {'RTD-Windows-11-Icons': str(base)}}):
                    self.assertEqual(presets.win11_base(self.studio)[0], 'RTD-Windows-11-Icons')

    def test_repair_does_not_follow_links(self):
        # Check repair does not follow links.
        item = presets.plus_themes()[0]
        name = presets.palette_icons(self.studio, item)
        places = self.studio.data / 'icons' / name / 'places'
        desktop = places / 'user-desktop.svg'
        desktop.unlink()
        desktop.symlink_to(self.studio.home / 'absent')
        presets.palette_icons(self.studio, item)
        self.assertTrue(desktop.is_symlink())
        self.assertFalse(desktop.exists())
        places.rename(places.parent / 'old')
        places.symlink_to('old')
        with self.assertRaises(ValueError):
            presets.palette_icons(self.studio, item)

    def test_each_plus_choice_is_independent(self):
        # Check each plus choice is independent.

        for part, expected in {
            'icons': {(INTERFACE, 'icon-theme')},
            'wallpaper': {(BACKGROUND, k) for k in ('picture-uri', 'picture-uri-dark', 'picture-options')},
            'accent': {(INTERFACE, 'accent-color')},
            'cursor': {(INTERFACE, 'cursor-theme')},
            'tint': set(),
            'shell': {(SHELL, 'name'), (ext.SHELL, 'enabled-extensions')},
        }.items():
            with self.subTest(part=part), patch.object(ext, 'ensure') as ensure, \
                    patch.object(ext, 'status', return_value=''), patch.object(presets, 'pointer', return_value='Test') as pointer, \
                    patch.object(presets, 'palette_icons', wraps=presets.palette_icons) as icons:
                original_inventory = self.studio.installed
                inventory = original_inventory()
                inventory['cursor']['Test'] = ''
                before = self.settings.values.copy()
                with patch.object(self.studio, 'installed', side_effect=lambda: inventory if part == 'cursor' else original_inventory()):
                    presets.apply(self.studio, 'plus', 'world-traveler', parts={part})
                changed = {k for k, v in self.settings.values.items() if before.get(k, "'original'") != v}
                self.assertEqual(changed, expected)
                self.assertEqual(ensure.called, part == 'shell')
                self.assertEqual(icons.called, part == 'icons')
                self.assertEqual(pointer.called, part == 'cursor')
                self.assertEqual('#157468' in self.css.read_text(), part == 'tint')
                self.studio.recover(True)
                self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_plus_selection_uses_one_undo_and_skips_unselected_wallpaper(self):
        # Check plus selection uses one undo and skips unselected wallpaper.
        with patch.object(presets, 'plus_themes', return_value=[dict(presets.plus_themes()[0], wallpaper='/absent')]):
            presets.apply(self.studio, 'plus', 'architecture', parts={'icons', 'tint'})
        self.assertIn('#905022', self.css.read_text())
        self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), "'RTD-Plus-Win11-architecture'")
        self.assertNotIn((BACKGROUND, 'picture-uri'), self.settings.values)
        self.assertNotIn((INTERFACE, 'accent-color'), self.settings.values)
        self.studio.recover(True)
        self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), "'original'")
        self.assertEqual(self.css.read_text(), '/* independent styling */')

        for parts in (set(), {'unknown'}):
            with self.assertRaises(StudioError):
                presets.apply(self.studio, 'plus', 'architecture', parts=parts)

    def test_tints_use_translucent_surfaces_only(self):
        # Check tints use translucent surfaces only.
        from gtk4_styles import PLUS_START, TINT_STRENGTH, tint_sample
        self.assertEqual(len(presets.PALETTES), 19)
        self.assertEqual(TINT_STRENGTH, .08)
        self.assertEqual(tint_sample('#ffffff', '#941639'), '#f6ecef')
        self.assertEqual(tint_sample('#27272b', '#941639'), '#30262c')
        before = self.settings.values.copy()
        css3 = self.studio.config / 'gtk-3.0/gtk.css'
        css3.parent.mkdir()
        original = b'/* personal */\r\nbutton { border-radius: 12px; }'
        css3.write_bytes(original)
        self.css.write_bytes(original)
        with patch.object(ext, 'ensure', side_effect=AssertionError), patch.object(presets, 'palette_icons', side_effect=AssertionError):

            for item in presets.plus_themes():
                key = item['id']
                with self.subTest(key=key):
                    presets.apply(self.studio, 'plus', key, colors='only')
                    self.assertEqual(self.settings.values, before)
                    self.assertEqual(css3.read_bytes(), self.css.read_bytes())
                    self.assertTrue(self.css.read_bytes().startswith(original))
                    self.assertEqual(self.css.read_text().count(PLUS_START), 1)
                    rules = self.css.read_text().split(PLUS_START)[1]
                    self.assertNotRegex(rules, r'@import|url\(|padding|margin|font|radius|border|width|height|shadow')
                    self.assertIn(f"alpha({item['tint']}, {TINT_STRENGTH})", rules)
                    self.assertNotRegex(rules, r'headerbar|titlebar|button|:selected|selection|color:|@define-color')
                    self.assertIn('window.background', rules)
                    self.assertIn('.view', rules)

        self.studio.clear_plus_colors()
        self.assertEqual(self.css.read_bytes(), original)
        self.assertEqual(css3.read_bytes(), original)
        self.studio.recover(True)
        self.assertIn('#157468', self.css.read_text())

    def test_reapplying_replaces_old_solid_colors_without_reset(self):
        # Check reapplying replaces old solid colors without reset.
        from gtk4_styles import PLUS_START, PLUS_END
        original = self.css.read_text()
        self.css.write_text(original + PLUS_START + 'headerbar { background-color: #800000; }' + PLUS_END)
        presets.apply(self.studio, 'plus', 'jazz', colors='only')
        self.assertNotIn('headerbar', self.css.read_text())
        self.assertEqual(self.css.read_text().count(PLUS_START), 1)
        self.studio.clear_plus_colors()
        self.assertEqual(self.css.read_text(), original)

    def test_palette_preserves_active_style_and_edits_across_undo(self):
        # Check palette preserves active style and edits across undo.
        theme = self.studio.data / 'themes/Windows-95/gtk-4.0/gtk.css'
        theme.parent.mkdir(parents=True)
        theme.write_text('button { border-radius: 6px; }')
        self.studio.apply(gtk='Windows-95', mode='dark')
        settings = self.settings.values.copy()
        base = self.css.read_bytes()
        presets.apply(self.studio, 'plus', 'jazz', colors='only')
        presets.apply(self.studio, 'plus', 'horror', colors='only')
        dark = self.css.with_name('gtk-dark.css')
        dark.write_text('/* later change */')
        extra = b'/* edited after Plus! */'
        self.css.write_bytes(self.css.read_bytes() + extra)
        Studio(settings=self.settings).recover(True)
        self.assertIn('#941639', self.css.read_text())
        self.assertNotIn('#70319a', self.css.read_text())
        self.studio.clear_plus_colors()
        self.assertEqual(self.css.read_bytes(), base + extra)
        self.assertEqual(dark.read_text(), '/* later change */')
        self.assertEqual(settings, self.settings.values)

    def test_tinted_artwork_and_linked_styles(self):
        # Check tinted artwork and linked styles.
        source = self.studio.home / 'custom.css'
        source.write_text('/* linked */')
        self.css.unlink()
        self.css.symlink_to(source)
        result = presets.apply(self.studio, 'plus', 'falling-leaves', colors='classic')
        self.assertIn('linked gtk-4.0', result)
        self.assertIn('falling-leaves.jpg', self.settings.get(BACKGROUND, 'picture-uri'))
        self.assertIn('#b64121', (self.studio.config / 'gtk-3.0/gtk.css').read_text())
        self.studio.recover(True)
        self.assertTrue(self.css.is_symlink())
        self.assertEqual(source.read_text(), '/* linked */')
        with self.assertRaises(StudioError):
            presets.apply(self.studio, 'plus', 'jazz', colors='only', tint_shell=True)

    def test_gtk_color_layers_parse_in_both_toolkits(self):
        # Check GTK color layers parse in both toolkits.
        import subprocess
        code = """
import gi, sys, presets, gtk4_styles
gi.require_version('Gtk', sys.argv[1])
from gi.repository import Gtk
provider = Gtk.CssProvider()
errors = []
provider.connect('parsing-error', lambda _, loc, error: errors.append(str(error)))
for item in presets.plus_themes():
    provider.load_from_data(gtk4_styles.plus_css(item['color'], item['tint']).encode())
if sys.argv[1] == '4.0':
    import studio
    for item in studio.looks() + presets.os_looks():
        provider.load_from_data(gtk4_styles.look_css(item).encode())
assert not errors, errors
"""

        for version in ('3.0', '4.0'):
            with self.subTest(gtk=version):
                subprocess.run([sys.executable, '-B', '-c', code, version],
                               cwd=Path(__file__).resolve().parents[1], check=True)

    def test_opt_in_shell_and_widgets_undo(self):
        # Check opt in shell and widgets undo.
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

    def test_tinted_shell_is_subtle_and_keeps_old_accent_theme(self):
        # Check tinted shell is subtle and keeps old accent theme.
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''):
            presets.apply(self.studio, 'plus', 'jazz', tint_shell=True)
            original = self.studio.data / 'themes/RTD-Plus-jazz/gnome-shell/gnome-shell.css'
            before = original.read_bytes()
            presets.apply(self.studio, 'plus', 'jazz', colors='tint', tint_shell=True)
            current = self.studio.data / 'themes/RTD-Plus-Tint-jazz-30262c/gnome-shell/gnome-shell.css'
            self.assertIn('#30262c', current.read_text())
            self.assertNotIn('border', current.read_text())
            self.assertEqual(original.read_bytes(), before)
            self.studio.recover(True)
            self.assertEqual(self.settings.get(SHELL, 'name'), "'RTD-Plus-jazz'")

    def test_reinstall_rolls_back_copy_failure(self):
        # Check reinstall rolls back copy failure.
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
        # Exercise the fallback for a missing native accent or matching cursor.
        with patch.object(self.settings, 'has', return_value=False), patch.object(presets, 'pointer', return_value=None):
            message = presets.apply(self.studio, 'plus', 'jazz')
        self.assertIn('no native accent', message)
        self.assertNotIn((INTERFACE, 'cursor-theme'), self.settings.values)
        self.assertIn('#167e84', self.css.read_text())

    def test_palette_switch_and_reset_preserve_original_css(self):
        # Check palette switch and reset preserve original CSS.
        presets.apply(self.studio, 'plus', 'jazz')
        presets.apply(self.studio, 'plus', 'garfield')
        self.assertEqual(self.css.read_text().count('/* RTD Plus! highlight */'), 1)
        self.assertNotIn('#167e84', self.css.read_text())
        self.studio.clear_gtk4()
        self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_look_folders_match_preview_inherit_apps_and_protect_edits(self):
        # Check look folders match preview inherit apps and protect edits.

        for look in looks():
            name = presets.look_icons(self.studio, look, 'Base')
            path = self.studio.data / 'icons' / name
            self.assertEqual(presets.inherited_icons(self.studio, name), 'Base')
            self.assertIn('Inherits=Base,Adwaita,hicolor', (path / 'index.theme').read_text())
            self.assertIn(presets.look_folder(look['color'], 'folder-pictures'),
                          (path / 'places/folder-pictures.svg').read_text())
            self.assertFalse((path / 'apps').exists())

        (path / 'places/folder.svg').write_text('personal')
        with self.assertRaisesRegex(ValueError, 'Changed Look icons'):
            presets.look_icons(self.studio, look, 'Base')
        self.assertEqual((path / 'places/folder.svg').read_text(), 'personal')

    def test_ember_dark_files_and_saved_look_survive_switch_and_undo(self):
        # Check ember dark files and saved look survive switch and undo.
        theme = self.studio.data / 'themes/Graphite-Dark/gtk-4.0/gtk.css'
        theme.parent.mkdir(parents=True)
        theme.write_text('.sidebar-pane { background-color: #e0e0e0; }')
        (self.studio.data / 'icons/default/cursors').mkdir(parents=True)
        base = self.studio.data / 'icons/Papirus-Dark'
        base.mkdir(parents=True)
        (base / 'index.theme').touch()
        registry = {'graphite': {'paths': [str(theme.parent.parent)]}, 'papirus': {'paths': [str(base)]}}
        with patch.object(Studio, 'install'), patch.object(Studio, 'registry', return_value=registry):
            self.studio.apply_look('ember-dark')
            text = self.css.read_text()
            self.assertIn('/* RTD Look: ember-dark */', text)
            self.assertIn('alpha(#ed5b00, 0.08)', text)
            self.assertNotIn('@import', text)
            self.assertNotIn('windowcontrols', text)
            self.assertFalse(self.css.with_name('gtk-dark.css').exists())
            self.assertEqual(self.settings.get(WM, 'button-layout'), "':minimize,maximize,close'")
            with self.assertRaisesRegex(StudioError, 'current Look'):
                self.studio.check_unused(base)
            self.studio.save_look('workday')
            saved = json.loads((self.studio.assets / 'looks.json').read_text())['workday']
            self.assertEqual(saved['icon_base'], 'Papirus-Dark')
            self.assertIn('papirus', saved['families'])
            self.studio.recover(True)
            self.assertEqual(self.css.read_text(), '/* independent styling */')
            self.studio.apply_look('workday')
            self.assertIn('RTD Look: ember-dark', self.css.read_text())
            self.studio.apply(gtk='Graphite-Dark')
            self.assertNotIn('RTD Look:', self.css.read_text())
            self.assertIn('background: @theme_bg_color', self.css.read_text())

    def test_full_look_resets_both_toolkits_and_undo_restores_exact_inputs(self):
        # Check full look resets both toolkits and undo restores exact inputs.

        for version in ('gtk-3.0', 'gtk-4.0'):
            root = self.studio.config / version
            root.mkdir(parents=True, exist_ok=True)
            (root / 'gtk.css').write_text('/* custom */ window { background: black; }')
            (root / 'gtk-dark.css').write_text('/* stale dark */')
            (root / 'settings.ini').write_bytes(
                b'[Settings]\r\ngtk-theme-name=Old\r\ngtk-application-prefer-dark-theme=1\r\n'
                b'gtk-decoration-layout=close:\r\ngtk-enable-animations=false\r\n')
            (root / 'bookmarks').write_text('unchanged')

        prior = {p: p.read_bytes() for p in self.studio.config.glob('gtk-*/*')}
        self.studio.apply(complete=True, look=next(item for item in looks() if item['id'] == 'slate-dark'))
        self.assertIn('RTD Look: slate-dark', self.css.read_text())
        self.assertNotIn('/* custom */', self.css.read_text())
        self.assertFalse((self.studio.config / 'gtk-3.0/gtk.css').exists())

        for version in ('gtk-3.0', 'gtk-4.0'):
            root = self.studio.config / version
            self.assertFalse((root / 'gtk-dark.css').exists())
            self.assertEqual((root / 'settings.ini').read_bytes(), b'[Settings]\r\ngtk-enable-animations=false\r\n')
            self.assertEqual((root / 'bookmarks').read_text(), 'unchanged')

        self.assertEqual(len(list((self.studio.state / 'history').iterdir())), 1)
        self.studio.recover(True)
        self.assertEqual(prior, {p: p.read_bytes() for p in self.studio.config.glob('gtk-*/*')})

    def test_full_look_failure_and_undo_preserve_link_targets_and_empty_profile(self):
        # Check full look failure and undo preserve link targets and empty profile.
        self.css.unlink()
        source = self.studio.home / 'custom.css'
        source.write_text('personal')
        dark = self.css.with_name('gtk-dark.css')
        dark.symlink_to(source)
        original = self.settings.set

        def fail(schema, key, value):
            # Interrupt the selected change to exercise rollback.
            if key == 'color-scheme' and value == "'prefer-dark'":
                raise StudioError('test failure')
            original(schema, key, value)

        with patch.object(self.settings, 'set', side_effect=fail), self.assertRaisesRegex(StudioError, 'rolled back'):
            self.studio.apply(complete=True, mode='dark', look=looks()[1])
        self.assertFalse(self.css.exists())
        self.assertEqual(dark.readlink(), source)
        self.assertEqual(source.read_text(), 'personal')
        self.studio.apply(complete=True, mode='dark', look=looks()[1])
        self.studio.apply(complete=True, mode='light', look=looks()[2])
        self.assertNotIn('aurora-dark', self.css.read_text())
        self.studio.recover(True)
        self.assertIn('aurora-dark', self.css.read_text())
        self.assertFalse(dark.is_symlink())

    def test_top_panel_variants_are_independent_and_reversible(self):
        base = self.studio.data / 'themes/My Theme/gnome-shell/gnome-shell.css'
        base.parent.mkdir(parents=True)
        base.write_text('#panel { color: white; }')
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''):
            for name in ('', 'My Theme'):
                self.settings.values[SHELL, 'name'] = quote(name)
                for flags in ((True, False), (False, True), (True, True)):
                    presets.apply_panel(self.studio, name, *flags)
                    current = self.settings.get(SHELL, 'name').strip("'")
                    entries = self.studio.installed()['shell']
                    self.assertEqual(presets.panel_selection(current, entries), (name, *flags))
                    css = (Path(entries[current]) / 'gnome-shell/gnome-shell.css').read_text()
                    self.assertEqual(base.as_uri() in css, bool(name))
                    self.assertEqual('border-radius' in css, flags[0])
                    self.assertEqual('background-color: transparent' in css, flags[1])
                    self.studio.recover(True)
                    self.assertEqual(self.settings.get(SHELL, 'name'), quote(name))
                presets.apply_panel(self.studio, name, False, False)
                self.assertEqual(self.settings.get(SHELL, 'name'), quote(name))
        self.assertEqual(base.read_text(), '#panel { color: white; }')

    def test_widget_and_shell_are_independent_even_when_names_match(self):
        # Check widget and shell are independent even when names match.
        base = self.studio.data / 'themes/Shared-Dark'

        for name in ('gtk-3.0/gtk.css', 'gtk-4.0/gtk.css', 'gnome-shell/gnome-shell.css'):
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('/* test */')

        before = self.settings.values.copy()
        with patch.object(ext, 'ensure', side_effect=AssertionError('widget changed extensions')):
            self.studio.apply(gtk='Shared-Dark')
        self.assertEqual(self.settings.values, {**before, (INTERFACE, 'gtk-theme'): "'Shared-Dark'"})
        self.assertIn((base / 'gtk-4.0/gtk.css').as_uri(), self.css.read_text())
        css = self.css.read_bytes()
        with patch.object(ext, 'ensure') as ensure, patch.object(ext, 'status', return_value=''):
            self.studio.apply(shell='Shared-Dark')
        ensure.assert_called_once_with(self.studio.data, [ext.USER_THEMES])
        self.assertEqual(self.settings.get(SHELL, 'name'), "'Shared-Dark'")
        self.assertEqual(self.settings.get(INTERFACE, 'gtk-theme'), "'Shared-Dark'")
        self.assertEqual(self.css.read_bytes(), css)
        self.studio.apply(shell='')
        self.assertEqual(self.settings.get(SHELL, 'name'), "''")
        self.assertEqual(self.css.read_bytes(), css)
        self.studio.recover(True)
        self.assertEqual(self.settings.get(SHELL, 'name'), "'Shared-Dark'")
        self.assertNotIn((INTERFACE, 'color-scheme'), self.settings.values)
        self.assertNotIn((INTERFACE, 'icon-theme'), self.settings.values)

    def test_gtk3_only_widget_does_not_restore_a_previous_os_layer(self):
        # Check gtk3 only widget does not restore a previous os layer.

        for name, version in [('Modern', '4.0'), ('Old', '3.0')]:
            path = self.studio.data / 'themes' / name / f'gtk-{version}/gtk.css'
            path.parent.mkdir(parents=True)
            path.touch()

        self.studio.apply(complete=True, look=presets.os_looks()[0])
        self.assertIn('RTD Look: classic-light', self.css.read_text())
        self.studio.apply(gtk='Modern')
        self.studio.apply(gtk='Old')
        self.assertFalse(self.css.exists())
        self.studio.recover(True)
        self.assertIn('Modern/gtk-4.0', self.css.read_text())

    def test_shell_only_change_releases_only_managed_panel_colors_and_undo_restores_them(self):
        # Check shell only change releases only managed panel colors and undo restores them.
        panel = ext.SCHEMAS[ext.PANEL][0]

        for name in ('Windows-95', 'After'):
            directory = self.studio.data / 'themes' / name

            for style in ('gtk-4.0/gtk.css', 'gnome-shell/gnome-shell.css'):
                path = directory / style
                path.parent.mkdir(parents=True)
                path.write_text('#panel { background-color: #272727; }')

        icons = self.studio.data / 'icons/Chicago95'
        icons.mkdir(parents=True)
        (icons / 'index.theme').touch()
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''):
            presets.apply(self.studio, 'os', 'classic-light', sounds=False)
            layout = self.studio.prior_layout()
            css = self.css.read_bytes()
            # A change in the extension's own settings is not ours to overwrite.
            minimized = (panel, 'group-apps-label-font-color-minimized')
            self.settings.values[minimized] = "'#aaaabb'"
            self.studio.apply(shell='After')
            self.assertEqual(self.settings.get(panel, 'trans-use-custom-bg'), 'false')
            self.assertEqual(self.settings.get(panel, 'trans-use-custom-opacity'), 'false')
            self.assertEqual(self.settings.get(panel, 'group-apps-label-font-color'), "'#ffffff'")
            self.assertEqual(self.settings.get(*minimized), "'#aaaabb'")
            self.assertEqual(self.settings.get(panel, 'panel-position'), "'BOTTOM'")
            self.assertEqual(self.settings.get(INTERFACE, 'icon-theme'), "'Chicago95'")
            self.assertEqual(self.css.read_bytes(), css)
            self.studio.recover(True)
            self.assertEqual(self.studio.prior_layout(), layout)
            self.assertEqual(self.settings.get(panel, 'trans-use-custom-bg'), 'true')
            self.assertEqual(self.settings.get(panel, 'group-apps-label-font-color'), "'#111111'")
            self.assertEqual(self.settings.get(*minimized), "'#aaaabb'")

    def test_windows_panel_palette_and_files_rules_do_not_follow_the_next_os(self):
        # Check Windows panel palette and files rules do not follow the next os.
        from gtk4_styles import luminance
        panel = ext.SCHEMAS[ext.PANEL][0]
        self.settings.values[panel, 'trans-bg-color'] = "'#543210'"
        items = {item['id']: item for item in presets.os_looks()}

        for item in items.values():

            for kind, asset in (('gtk', 'gtk-4.0/gtk.css'), ('gtk', 'gnome-shell/gnome-shell.css'),
                                ('icons', 'index.theme')):
                root = 'icons' if kind == 'icons' else 'themes'
                path = self.studio.data / root / item[kind] / asset
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()

        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''):

            for key in ('classic-dark', 'classic-light', 'win10-dark', 'win10-light', 'mac-light', 'classic-light'):
                with self.subTest(key=key):
                    presets.apply(self.studio, 'os', key, sounds=False)
                    css = self.css.read_text()
                    self.assertEqual(css.count('RTD Look:'), 1)
                    self.assertIn(f'RTD Look: {key}', css)
                    shell = self.settings.get(SHELL, 'name').strip("'")
                    if key == 'mac-light':
                        self.assertEqual(shell, 'WhiteSur-Light')
                        self.assertEqual(self.settings.get(panel, 'trans-bg-color'), "'#543210'")
                        self.assertIn('radial-gradient', css)
                        self.assertNotIn('NautilusPathBar', css)
                        continue
                    self.assertIn('NautilusPathBar', css)
                    self.assertNotIn('radial-gradient', css)
                    self.assertEqual('outset' in css, key.startswith('classic'))
                    self.assertEqual(self.settings.get(WM, 'button-layout'), "':minimize,maximize,close'")
                    path = self.studio.data / 'themes' / shell / 'gnome-shell/gnome-shell.css'
                    text = path.read_text()

                    for selector in ('#panelApplications', '.apps-menu', '.popup-menu-item', '.clock', '.overview-label'):
                        self.assertIn(selector, text)

                    bg = self.settings.get(panel, 'trans-bg-color').strip("'")

                    for label in ('group-apps-label-font-color', 'group-apps-label-font-color-minimized'):
                        fg = self.settings.get(panel, label).strip("'")
                        high, low = sorted([luminance(bg), luminance(fg)], reverse=True)
                        self.assertGreaterEqual((high + .05) / (low + .05), 4.5)
                        self.assertIn(f'color: {fg}', text)

            self.studio.recover(True)
            self.assertEqual(self.settings.get(SHELL, 'name'), "'WhiteSur-Light'")
            self.assertIn('RTD Look: mac-light', self.css.read_text())
            self.assertEqual(self.settings.get(panel, 'trans-bg-color'), "'#543210'")

    def test_all_os_layouts_and_undo(self):
        # Check all os layouts and undo.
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
                self.assertEqual(audio.active(self.studio)[0], item['sounds'])
                self.assertTrue(audio.login_entry(self.studio).is_file())
                self.assertEqual(self.settings.get(audio.SCHEMA, 'event-sounds'), 'true')
                mac = item['layout'] == 'dock'
                text = self.css.read_text()
                self.assertIn('RTD Look: ' + item['id'], text)
                self.assertNotIn('Restore the symbolic controls', text)
                if mac:
                    self.assertEqual(self.settings.get('org.gnome.shell.extensions.dash-to-dock', 'autohide'), 'false')
                else:
                    self.assertEqual(self.settings.get('org.gnome.shell.extensions.dash-to-panel', 'panel-lengths'), "'{}'")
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
        # Check mac to community look restores layout across processes.
        dock = 'org.gnome.shell.extensions.dash-to-dock'
        self.settings.values[dock, 'background-opacity'] = '0.5'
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
            self.settings.values[dock, 'background-opacity'] = '0.80000000000000004'
            studio = Studio(settings=self.settings)
            studio.apply_look('aurora-light')
            self.assertEqual(self.settings.get(dock, 'background-opacity'), '0.5')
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
        # Check shell reapply refreshes stale stylesheet and undo restores order.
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
        # Check shell controllers stop before the theme write and undo restores both.
        css = self.studio.data / 'themes/Orchis-Dark/gnome-shell/gnome-shell.css'
        css.parent.mkdir(parents=True)
        css.touch()
        enabled = (ext.SHELL, 'enabled-extensions')
        self.settings.values[enabled] = repr(['other', *ext.THEME_CONTROLLERS, ext.DOCK, ext.USER_THEMES])
        self.settings.values[SHELL, 'name'] = "'Fluent-round-teal-Dark'"
        before = self.settings.values.copy()

        def finish_disable(controllers):
            # Complete the simulated extension shutdown.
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
        # Check declining controller change preserves theme and extensions.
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
        # Check layout only preserves other theme controllers.
        self.settings.values[ext.SHELL, 'enabled-extensions'] = repr(list(ext.THEME_CONTROLLERS))
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''), \
                patch.object(ext.requirements, 'confirm', side_effect=AssertionError):
            self.studio.apply(layout='panel')
        self.assertEqual(ext.theme_conflicts(self.settings), list(ext.THEME_CONTROLLERS))
        self.settings.values[ext.SHELL, 'disabled-extensions'] = repr(list(ext.THEME_CONTROLLERS))
        self.assertEqual(ext.theme_conflicts(self.settings), [])

    def test_failed_shell_refresh_restores_the_original_name(self):
        # Check failed shell refresh restores the original name.
        self.settings.values[SHELL, 'name'] = "'Orchis-Dark'"
        write = self.settings.set
        failures = [False, True, False]

        def fail_second_write(schema, key, value):
            # Interrupt the second write to check restoration.
            if failures.pop(0):
                raise StudioError('Interrupted reload')
            write(schema, key, value)

        with patch.object(self.settings, 'set', side_effect=fail_second_write):
            with self.assertRaisesRegex(StudioError, 'rolled back'):
                self.studio.transaction([(SHELL, 'name', "'Orchis-Dark'")])
        self.assertEqual(self.settings.get(SHELL, 'name'), "'Orchis-Dark'")

    def test_plus_tint_replaces_look_wash_without_changing_layout(self):
        # Check plus tint replaces look wash without changing layout.
        self.studio.apply(complete=True, look=looks()[0])
        before = self.css.read_bytes()
        settings = self.settings.values.copy()
        presets.apply(self.studio, 'plus', 'jazz', colors='only')
        self.assertEqual(self.settings.values, settings)
        jazz = next(item for item in presets.plus_themes() if item['id'] == 'jazz')
        self.assertIn(jazz['tint'], self.css.read_text())
        self.assertNotIn(looks()[0]['color'], self.css.read_text())
        self.studio.recover(True)
        self.assertEqual(self.css.read_bytes(), before)

    def test_compact_css_is_scoped_and_reversible(self):
        # Check compact CSS is scoped and reversible.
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
        # A partial GTK change (unlike a full Look) restores the personal baseline.
        self.studio.apply(gtk='Adwaita')
        self.assertEqual(self.css.read_text(), '/* independent styling */')
        self.assertEqual(css3.read_bytes(), b'/* user CSS */\r\n')
        self.studio.recover(True)
        self.assertIn('min-height: 22px', css3.read_text())
        self.assertIn('min-height: 22px', self.css.read_text())
        self.assertIn('#167e84', self.css.read_text())

    def test_explicit_reset_does_not_restore_stale_css_or_gtk_preferences(self):
        # Check explicit reset does not restore stale CSS or GTK preferences.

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
        # Check reset stays clean after another look.
        theme = self.studio.data / 'themes/Windows-95/gtk-4.0/gtk.css'
        theme.parent.mkdir(parents=True)
        theme.touch()
        self.studio.apply(gtk='Windows-95')
        self.studio.reset()
        self.studio.apply(gtk='Windows-95')
        self.studio.apply(gtk='Adwaita', complete=True)
        self.assertFalse(self.css.exists())

    def test_ubuntu_reset_unlinks_css_without_editing_its_target(self):
        # Check Ubuntu reset unlinks CSS without editing its target.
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
        # Check failed reset restores CSS settings and old baselines.
        ini = self.css.with_name('settings.ini')
        ini.write_text('[Settings]\ngtk-application-prefer-dark-theme=1\n')

        for path in self.studio.gtk4_baselines():
            path.mkdir(parents=True)
            (path / 'marker').touch()

        write = self.settings.set

        def fail_once(schema, key, value):
            # Fail the first attempt but allow cleanup.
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
        # Check files quit checks session instead of exit status.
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
        # Check partial selection skips layout and GTK.
        self.settings.values[WM, 'button-layout'] = "'close,minimize,maximize:'"
        self.studio.apply(mode='dark')
        self.assertEqual(self.settings.get(WM, 'button-layout'), "'close,minimize,maximize:'")
        self.assertFalse(self.studio.layout_file().exists())
        self.assertEqual(self.css.read_text(), '/* independent styling */')

    def test_unknown_preset_never_installs(self):
        # Check unknown preset never installs.
        with patch.object(self.studio, 'install', side_effect=AssertionError):
            with self.assertRaises(StudioError):
                presets.apply(self.studio, 'os', '../../bad')

    def test_upgrade_from_previous_os_snapshot(self):
        # Check upgrade from previous os snapshot.
        with patch.object(ext, 'ensure'), patch.object(ext, 'status', return_value=''):
            self.studio.transaction([(WM, 'button-layout', "'close,minimize,maximize:'"),
                                     ('org.gnome.shell.extensions.dash-to-dock', 'dock-fixed', 'true'),
                                     (ext.SHELL, 'enabled-extensions', repr(['other', ext.DOCK]))])
            self.studio.apply(gtk='Adwaita', complete=True)
            self.assertEqual(self.settings.get(WM, 'button-layout'), "':minimize,maximize,close'")
            self.assertIn(ext.UBUNTU_DOCK, self.settings.get(ext.SHELL, 'enabled-extensions'))
            self.assertNotIn(ext.DOCK, self.settings.get(ext.SHELL, 'enabled-extensions'))

    def test_overview_merge_and_reset_keep_custom_categories(self):
        # Check overview merge and reset keep custom categories.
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
