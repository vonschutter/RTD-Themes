"""Exercise the local catalog without writing to a live desktop session."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plus
import gnome_extensions as extensions


class Settings:
    def __init__(self):
        self.values = {"enabled-extensions": "['unrelated', 'ubuntu-dock@ubuntu.com']",
                       "disabled-extensions": repr([extensions.USER_THEMES, "another"]),
                       "disable-user-extensions": "true"}

    def has(self, schema, key):
        return True

    def get(self, schema, key):
        return self.values.get(key, "'original'")

    def default(self, schema, key):
        return "'default'"

    def check(self, schema, key, value):
        pass

    def set(self, schema, key, value):
        self.values[key] = value


class PlusTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        env = patch.dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / "data"),
                         XDG_CONFIG_HOME=str(home / "config"), XDG_STATE_HOME=str(home / "state"))
        env.start()
        self.addCleanup(env.stop)
        self.library = plus.Library()
        self.settings = Settings()
        self.library.engine.settings_backend = self.settings

    def test_layout_alone_preserves_other_extensions_and_undo(self):
        before = self.settings.values.copy()
        with patch.object(extensions, "ensure") as ensure, patch.object(extensions, "status", return_value=""):
            self.library.apply("classic-95", ["layout"])
        ensure.assert_called_once_with(self.library.engine.data, [extensions.PANEL])
        self.assertEqual(self.settings.values["enabled-extensions"], repr(["unrelated", extensions.PANEL]))
        self.assertIn(extensions.UBUNTU_DOCK, self.settings.values["disabled-extensions"])
        self.assertEqual(self.settings.values["disable-user-extensions"], "false")
        self.assertNotIn("gtk-theme", self.settings.values)
        self.library.engine.recover(undo=True)
        self.assertEqual(self.settings.values, before)

    def test_shell_only_installs_matching_theme_and_queues_activation(self):
        def unpack(filename, dest):
            css = dest / "Windows-95/gnome-shell/gnome-shell.css"
            css.parent.mkdir(parents=True)
            css.write_text("stage {}")
            return dest
        with patch.object(self.library, "unpack", unpack), patch.object(extensions, "ensure") as ensure, \
                patch.object(extensions, "command", return_value=""):
            message = self.library.apply("classic-95", ["shell"])
        self.assertIn("Log out", message)
        ensure.assert_called_once_with(self.library.engine.data, [extensions.USER_THEMES])
        self.assertEqual(self.settings.values["name"], "'Windows-95'")
        self.assertNotIn(extensions.USER_THEMES, self.settings.values["disabled-extensions"])
        self.assertIn(extensions.UBUNTU_DOCK, self.settings.values["enabled-extensions"])
        self.assertNotIn("gtk-theme", self.settings.values)

    def test_gtk4_changes_are_reversible_and_only_touch_styles(self):
        engine = self.library.engine
        css = engine.config / "gtk-4.0/gtk.css"
        css.parent.mkdir(parents=True)
        css.write_text("before")
        theme = engine.data / "themes/Example Theme/gtk-4.0/gtk.css"
        theme.parent.mkdir(parents=True)
        theme.write_text("button { color: red; }")
        dark = css.with_name("gtk-dark.css")
        dark.symlink_to(css.name)
        engine.apply(gtk="Example Theme")
        self.assertEqual(self.settings.values["theme"], "'Example Theme'")
        self.assertIn(theme.as_uri(), css.read_text())
        self.assertEqual(dark.read_text(), css.read_text())
        untouched = css.with_name("settings.ini")
        untouched.write_text("new preferences")
        engine.recover(undo=True)
        self.assertEqual(css.read_text(), "before")
        self.assertEqual(dark.readlink(), Path("gtk.css"))
        self.assertEqual(untouched.read_text(), "new preferences")
        self.assertEqual(self.settings.values["theme"], "'original'")

    @unittest.skipUnless(shutil.which("glib-compile-resources"), "requires GLib resource compiler")
    def test_gresource_based_styles_work_without_gtk_registering_the_theme(self):
        engine = self.library.engine
        root = engine.data / "themes/Resource/gtk-4.0"
        root.mkdir(parents=True)
        (root / "gtk.css").write_text('@import url("resource:///test/main.css");')
        (root / "main.css").write_text("button { color: red; }")
        (root / "assets.xml").write_text('<gresources><gresource prefix="/test">'
                                         '<file>main.css</file></gresource></gresources>')
        subprocess.run(["glib-compile-resources", "assets.xml", "--target=gtk.gresource"], cwd=root, check=True)
        engine.apply(gtk="Resource")
        imported = next((engine.state / "gtk4-resources").glob("*/test/main.css"))
        self.assertIn(imported.as_uri(), (engine.config / "gtk-4.0/gtk.css").read_text())
        self.assertEqual(imported.read_text(), "button { color: red; }")

    def test_launcher_icons_are_distinct_and_bundled(self):
        icons = set()
        for module in ("theme-manager", "Theme-Studio"):
            folder = plus.HERE.parent / module
            entry, = json.loads((folder / "tools.json").read_text()).values()
            path = Path(entry["icon"]).relative_to("/opt/rtd/modules")
            self.assertTrue((plus.HERE.parent / path).is_file())
            icons.add(path.name)
        self.assertEqual(len(icons), 2)
        engine = self.library.engine
        engine.add_launcher()
        launcher = engine.data / "applications/rtd-theme-studio.desktop"
        self.assertIn(f"Icon={plus.HERE.parent}/Theme-Studio/Media_files/rtd-theme-studio.svg", launcher.read_text())

    def test_selective_apply_and_undo_preserve_unrelated_files(self):
        with patch.object(self.library, "unpack", side_effect=AssertionError("unexpected extraction")):
            self.library.apply("classic-95", ["wallpaper"])
        self.assertIn("picture-uri", self.settings.values)
        self.assertNotIn("gtk-theme", self.settings.values)
        css = self.library.engine.config / "gtk-4.0/gtk.css"
        css.parent.mkdir(parents=True)
        css.write_text("custom")
        self.library.engine.recover(undo=True)
        self.assertEqual(self.settings.values["picture-uri"], "'original'")
        self.assertEqual(css.read_text(), "custom")

    def test_save_reload_and_apply_user_theme(self):
        key = self.library.save("Evening 1", {"gtk": "Adwaita", "mode": "dark"})
        self.assertEqual(key, "evening-1")
        with self.assertRaises(plus.StudioError):
            self.library.save("Evening 1", {"mode": "light"})
        other = plus.Library()
        other.engine.settings_backend = self.settings
        other.apply(key)
        self.assertEqual(self.settings.values["color-scheme"], "'prefer-dark'")
        self.assertEqual(self.settings.values["gtk-theme"], "'Adwaita'")
        self.assertFalse((other.engine.state.parent / "rtd-theme-studio").exists())

    @unittest.skipUnless((plus.BASE.parent / "RTD-Core-Admin-Tools/core/_rtd_library").exists(),
                         "requires sibling Core checkout")
    def test_reset_from_app_grid_without_term(self):
        engine = self.library.engine
        css = engine.config / "gtk-4.0/gtk.css"
        css.parent.mkdir(parents=True)
        css.write_text("/* RTD Theme Studio */\n")
        prefs = css.with_name("settings.ini")
        prefs.write_text("user settings")
        # Never reach the session bus or reset the tester's dconf database.
        for command in ("dconf", "busctl", "notify-send"):
            (engine.home / command).symlink_to("/usr/bin/true")
        env = dict(os.environ, GSETTINGS_BACKEND="memory", XDG_CURRENT_DESKTOP="GNOME",
                   DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent", PATH=str(engine.home) + ":" + os.environ["PATH"])
        env.pop("TERM", None)
        result = subprocess.run([plus.HERE / "rtd-theme-manager", "--apply-profile", "distro-reset"],
                                env=env, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("tput:", result.stderr)
        self.assertFalse(css.exists())
        self.assertEqual(prefs.read_text(), "user settings")

    def test_invalid_archive_cannot_install(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            bad = folder / "test.7z"
            bad.write_bytes(b"broken")
            with self.assertRaisesRegex(plus.StudioError, "Unexpected contents"):
                plus.extract(bad, "invalid", folder)

    @unittest.skipUnless(os.getenv("RTD_TEST_ARCHIVES"), "set RTD_TEST_ARCHIVES=1 to unpack the release")
    @patch.object(extensions, "ensure")
    @patch.object(extensions, "status", return_value="")
    def test_offline_assets_and_plasma(self, status, ensure):
        for key, pack in self.library.packs():
            with self.subTest(key=key):
                self.library.apply(key)
                self.assertEqual(self.settings.values["gtk-theme"], repr(pack["gtk"]))
                self.assertEqual(self.settings.values["icon-theme"], repr(pack["icons"]))
                self.assertEqual(self.settings.values["name"], repr(pack["shell"]))
                self.assertIn(extensions.LAYOUTS[pack["layout"]], self.settings.values["enabled-extensions"])
                css = self.library.engine.config / "gtk-4.0/gtk.css"
                self.assertIn("window.csd", css.read_text())
                # GTK caches XDG search paths on its first import. Check each
                # installed pack in a fresh process, like a newly opened app.
                check = """
import gi, sys
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
provider = Gtk.CssProvider()
errors = []
provider.connect("parsing-error", lambda _, section, error: errors.append(error.message))
provider.load_from_path(sys.argv[1])
assert not errors, errors[:5]
icons = Gtk.IconTheme.new()
icons.set_theme_name(sys.argv[2])
missing = [name for name in sys.argv[3:] if not icons.has_icon(name)]
assert not missing, missing
"""
                from shortcut_icons import ALIASES
                subprocess.run([sys.executable, "-c", check, css, pack["icons"], *ALIASES],
                               env=dict(os.environ, GSETTINGS_BACKEND="memory"), check=True)
                if key == "classic-95":
                    self.assertEqual(pack["icons"], "Chicago95")
                    icons = self.library.engine.data / "icons/Chicago95"
                    for name in ("org.gnome.Nautilus", "org.gnome.Settings", "utilities-terminal"):
                        self.assertTrue((icons / "apps/48" / (name + ".png")).is_file())
                self.library.engine.recover(undo=True)
                self.assertFalse(css.exists())
        self.library.install_plasma()
        for name in ("RTD-Crisp", "RTD-Win11-Light", "RTD-Win11-Dark"):
            self.assertTrue((self.library.engine.data / "plasma/look-and-feel" / name / "metadata.json").is_file())


if __name__ == "__main__":
    unittest.main()
