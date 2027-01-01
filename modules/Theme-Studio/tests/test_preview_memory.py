#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_preview_memory.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Check GTK memory, sidebar navigation, installed galleries, slideshows and Plus!
#::               choices.
#:: Value:        Catch regressions in preview memory before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_preview_memory.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Check GTK memory, sidebar navigation, installed galleries, slideshows and Plus! choices.

Run python3 -B -m unittest discover -s tests -p test_preview_memory.py with
GTK 4, PyGObject and Libadwaita. Temporary homes and in-memory settings avoid
desktop changes. A display enables the window test; no elevation is needed.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE))

try:
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('Adw', '1')
    from gi.repository import Gtk
    GTK_AVAILABLE = True
except (ImportError, ValueError):
    GTK_AVAILABLE = False


@unittest.skipUnless(GTK_AVAILABLE, 'GTK4/Libadwaita bindings are unavailable')
class PreviewMemoryTests(unittest.TestCase):
    def test_all_previews_are_bounded_without_modifying_wallpapers(self):
        # Check all previews are bounded without modifying wallpapers.
        from studio import Studio, looks
        from studio_gtk import thumbnail_texture

        with tempfile.TemporaryDirectory() as directory:
            # Override XDG paths only in the test's isolated Studio instance.
            from unittest.mock import patch
            with patch.dict(os.environ, {name: str(Path(directory) / name) for name in (
                'XDG_DATA_HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME'
            )}):
                studio = Studio(home=directory)

                for look in looks():
                    source = studio.wallpaper(look)
                    before = source.read_bytes()
                    texture = thumbnail_texture(source)
                    self.assertEqual((texture.get_width(), texture.get_height()), (560, 315))
                    self.assertEqual(source.read_bytes(), before)
                    self.assertIn(b'width="3840" height="2160"', before)

    def test_every_plus_card_has_two_desktop_screenshots_and_a_folder(self):
        # Check every plus card has two desktop screenshots and a folder.
        import presets
        from studio_gtk import plus_preview, svg_pixbuf, thumbnail_texture

        for item in presets.plus_themes():
            with self.subTest(palette=item['id']):
                icon = svg_pixbuf(presets.folder_svg(item), 76, 76)
                self.assertEqual((icon.get_width(), icon.get_height()), (76, 76))

                for dark, mode in ((False, 'light'), (True, 'dark')):
                    path = plus_preview(item, dark)
                    self.assertEqual(path.name, f"{item['id']}-{mode}.jpg")
                    self.assertNotEqual(path, Path(item['wallpaper']))
                    texture = thumbnail_texture(path)
                    self.assertEqual((texture.get_width(), texture.get_height()), (560, 315))

    def test_os_cards_and_installed_shell_samples(self):
        # Check os cards and installed shell samples.
        import presets
        from gallery_gtk import shell_sample
        from studio_gtk import svg_pixbuf, thumbnail_texture

        for item in presets.os_looks():
            path = presets.MEDIA / 'os-previews' / (item['id'] + '.png')
            self.assertLessEqual(thumbnail_texture(path).get_width(), 560)

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'gnome-shell/gnome-shell.css'
            path.parent.mkdir()
            path.write_text('#panel { background-color: #121212; margin: 3px; border-radius: 9999px; }'
                            '.popup-menu .popup-menu-content { background-color: rgb(255,255,255); }'
                            '.quick-toggle:checked { background-color: #1555ee !important; }')
            sample = shell_sample('Example', temp)
            self.assertIn('fill="#121212"', sample)
            self.assertIn('fill="#ffffff"', sample)
            self.assertIn('fill="#1555ee"', sample)
            self.assertIn('rx="18"', sample)
            self.assertIn('Wi-Fi', sample)
            self.assertEqual(svg_pixbuf(sample, 560, 315).get_width(), 560)

    def test_open_gallery_stays_below_memory_budget(self):
        # Check open gallery stays below memory budget.
        if not Gtk.init_check():
            self.skipTest('No graphical display')
        script = """
import json, os, resource, sys, tempfile
sys.path.insert(0, sys.argv[1])
from studio import Studio
from studio_gtk import create_application
from gi.repository import GLib
with tempfile.TemporaryDirectory() as home:
    for name in ('XDG_DATA_HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME'):
        os.environ.pop(name, None)
    app = create_application(Studio(home=home))
    def measure():
        window = app.get_active_window()
        states = [window.plus_checks['sounds'].get_active(), window.os_sound.get_active(),
                  len(window.sound_rows['os']) == 6, len(window.sound_rows['plus']) == 19]
        states.append(len(window.nav_rows) == 11)
        states.append(all(window.nav_rows[k].get_header().get_mapped() for k in ('wallpapers','elements')))
        states.append(window.stack.get_page(window.stack.get_child_by_name('theme')).get_title() == 'Widget Themes')
        states.append(window.stack.get_page(window.stack.get_child_by_name('shell')).get_title() == 'GNOME Shell Themes')
        window.navigation.emit('row-activated', window.nav_rows['manage'])
        states.append(window.stack.get_visible_child_name() == 'manage')
        states.append(window.page_title.get_label() == 'Library')
        window.stack.set_visible_child_name('icons')
        states.append(window.navigation.get_selected_row() == window.nav_rows['icons'])
        if hasattr(window, 'split'):
            window.split.set_collapsed(True)
            window.sidebar_toggle.set_active(True)
            window.navigation.emit('row-activated', window.nav_rows['looks'])
            states.append(not window.split.get_show_sidebar())
            window.split.set_collapsed(False)
        for name in ('theme', 'shell', 'icons'):
            window.stack.set_visible_child_name(name)
            browser = window.browsers[name]
            states.append(browser.installed.get_visible() and not browser.catalog.get_visible())
            browser.toggle.set_active(True)
            states.append(not browser.installed.get_visible() and browser.catalog.get_visible())
            browser.toggle.set_active(False)
        window.browsers['icons'].toggle.set_active(True)
        status, button, profiles, _, selector = window.family_cards['icons', 'win11']
        for query in ('win', 'win11', 'Windows 11', 'Win 11'):
            window.search.set_text(query)
            window.filter_items()
            states.append(button.get_parent().get_parent().get_visible())
        states.append(profiles == ['default', 'all-colors'] and button.get_label() == 'Install family')
        window.search.set_text('')
        window.filter_items()
        for parts in (set(), {'sounds'}, {'icons'}, {'tint'}, {'wallpaper'}, {'tint', 'icons'}):
            for name, check in window.plus_checks.items():
                check.set_active(name in parts)
            states.append(window.sound_selectors['plus'].get_sensitive() == ('sounds' in parts))
            states.append(all(row.get_visible() == ('sounds' in parts) for row, *_ in window.sound_rows['plus']))
            states.append(len(window.plus_cards) == 19 and all(
                button.get_sensitive() == bool(parts) and
                folder.get_visible() == ('icons' in parts) and
                swatches.get_visible() == ('tint' in parts)
                for button, folder, swatches, _ in window.plus_cards))
        from pathlib import Path
        from unittest.mock import patch
        for name, component in (('theme', 'gtk'), ('shell', 'shell')):
            window.stack.set_visible_child_name(name)
            browser = window.browsers[name]
            browser.inventory = {'gtk': {'Shared-Dark': '', 'Widget only': ''},
                                 'shell': {'Shared-Dark': '', 'Shell only': ''}}
            window.search.set_text('Shared')
            browser.render()
            states.append(browser.installed.get_child_at_index(1) is None)
            button = browser.installed.get_child_at_index(0).get_child().get_last_child()
            with patch.object(window, 'perform', side_effect=lambda fn: fn()), patch.object(browser.studio, 'apply') as apply:
                button.emit('clicked')
                states.append(apply.call_args.kwargs == {component: 'Shared-Dark'})
        gallery = window.wallpapers
        from theme_archives import media_directory
        files = sorted(media_directory('wallpaper/Plus98.zip').glob('*.jpg'))
        gallery.ready({'First': files[:10], 'Second': files[10:]})
        gallery.add([files[0], files[-1], files[0]])
        states.append(gallery.items() == [files[0], files[-1]])
        gallery.timer.set_value(30)
        with patch.object(window, 'perform', side_effect=lambda fn: fn()), patch('wallpapers.apply') as apply:
            gallery.play.emit('clicked')
            states.append(apply.call_args.args[1] == gallery.items() and apply.call_args.kwargs['minutes'] == 30)
        print(json.dumps({'peak_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                          'controls': all(states)}))
        app.quit()
        return False
    GLib.timeout_add_seconds(3, measure)
    app.run([])
"""
        result = subprocess.run(
            [sys.executable, '-c', script, str(MODULE)], capture_output=True,
            text=True, timeout=30,
            env={**os.environ, 'GSETTINGS_BACKEND': 'memory', 'GSK_RENDERER': 'cairo',
                 'PYTHONDONTWRITEBYTECODE': '1'},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertTrue(report['controls'])
        peak = report['peak_kib']
        # A 2 GiB guest must also accommodate GNOME and the rest of the system.
        # Full-resolution gallery decoding exceeds this deliberately loose budget.
        self.assertLess(peak, 768 * 1024, f'Gallery peak was {peak / 1024:.0f} MiB')


if __name__ == '__main__':
    unittest.main()
