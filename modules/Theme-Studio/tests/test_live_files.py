#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_live_files.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Verify opt-in Files integration, adaptive colors and reversible GTK provider
#::               swaps.
#:: Value:        Catch regressions in live files before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_live_files.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Verify opt-in Files integration, adaptive colors and reversible GTK provider swaps.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_live_files.py.
Uses temporary profiles and mocked authorization, without installing packages or
touching a real desktop. A subprocess with Nautilus 4 bindings tests the watcher.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE))
import desktop
import gtk4_styles as styles
import theme_requirements as requirements
from studio import Studio, StudioError, looks


class LiveFilesTests(unittest.TestCase):
    def setUp(self):
        # Isolate Files integration settings from the desktop session.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name, XDG_CONFIG_HOME=str(home / 'config'),
                         XDG_DATA_HOME=str(home / 'data'), XDG_STATE_HOME=str(home / 'state'))
        env.start()
        self.addCleanup(env.stop)
        self.studio = Studio()
        self.link = self.studio.data / 'nautilus-python/extensions/rtd_live_files.py'

    def test_enable_disable_and_status(self):
        # Check enable disable and status.
        with patch.object(requirements, 'system_tool', return_value='/usr/bin/nautilus'), \
                patch.object(requirements, 'confirm', return_value=True) as confirm, \
                patch.object(requirements, 'require') as require:
            self.assertEqual(desktop.live_files(self.studio, 'status'), 'off')
            self.assertFalse(self.link.parent.exists())
            desktop.live_files(self.studio, 'on')
            require.assert_called_once_with('nautilus-python')
            self.assertEqual(self.link.readlink(), MODULE / 'rtd_live_files.py')
            self.assertEqual(desktop.live_files(self.studio, 'status'), 'on')
            self.assertTrue(self.studio.state.is_dir())
            desktop.live_files(self.studio, 'on')
            self.assertEqual(confirm.call_count, 1)
            desktop.live_files(self.studio, 'off')
            self.assertFalse(self.link.is_symlink())
            self.assertEqual(confirm.call_count, 2)

    def test_declined_repair_or_unrelated_extension_is_preserved(self):
        # Check declined repair or unrelated extension is preserved.
        with patch.object(requirements, 'system_tool', return_value='/usr/bin/nautilus'), \
                patch.object(requirements, 'confirm', return_value=False), \
                patch.object(requirements, 'require', side_effect=AssertionError):
            with self.assertRaises(requirements.Cancelled):
                desktop.live_files(self.studio, 'on')
            self.assertFalse(self.link.is_symlink())
            self.link.parent.mkdir(parents=True)
            self.link.write_text('personal extension')

            for action in ('on', 'off'):
                with self.assertRaises(StudioError):
                    desktop.live_files(self.studio, action)

            self.assertEqual(self.link.read_text(), 'personal extension')

    def test_full_looks_do_not_pin_mode_or_stretch_native_controls(self):
        # Check full looks do not pin mode or stretch native controls.
        from presets import os_looks

        for look in looks() + os_looks():
            with self.subTest(look=look['id']):
                css = styles.look_css(look)

                for forced in ('@import', '@define-color', '--window-bg-color', 'border-radius: 50%'):
                    self.assertNotIn(forced, css)

                self.assertIn('window:not(.rtd-live-files)', css)
                if 'layout' not in look:
                    self.assertNotIn('windowcontrols', css)
                    self.assertIn('alpha(' + look['color'], css)
                elif look['layout'] == 'dock':
                    self.assertIn('radial-gradient(circle,', css)

    @unittest.skipUnless(requirements.available('nautilus-python'), 'Nautilus Python loader not installed')
    def test_watcher_skips_partial_writes_and_replaces_provider_without_accumulating(self):
        # Check watcher skips partial writes and replaces provider without accumulating.
        code = """
from unittest.mock import patch
from gi.repository import GLib
import rtd_live_files as ext
from gtk4_styles import MARKER
from pathlib import Path
state = Path(GLib.get_user_state_dir()) / 'rtd-theme-studio'
state.mkdir(parents=True)
with patch.object(ext.Gtk.StyleContext, 'add_provider_for_display') as add, \\
     patch.object(ext.Gtk.StyleContext, 'remove_provider_for_display') as remove:
    watch = ext.LiveStyles()
    watch.css.parent.mkdir(parents=True)
    pending = state / 'pending.json'
    pending.touch()
    watch.css.write_text(MARKER + ' window { color: red; }')
    watch.refresh()
    assert not add.called
    pending.unlink()
    watch.refresh()
    first = watch.provider
    assert first and add.call_count == 1
    watch.refresh()
    assert add.call_count == 1
    watch.css.write_text(MARKER + ' window { color: blue; }')
    watch.refresh()
    assert watch.provider != first and add.call_count == 2 and remove.call_count == 1
    watch.css.write_text('/* independent styling */')
    watch.refresh()
    assert watch.provider is None and remove.call_count == 2
    watch.monitor.cancel()
"""
        subprocess.run([sys.executable, '-B', '-c', code], check=True, cwd=MODULE,
                       env=dict(os.environ, GSETTINGS_BACKEND='memory'))
