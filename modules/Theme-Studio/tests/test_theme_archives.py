#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_theme_archives.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Test offline Theme Studio assets without changing the live desktop.
#:: Value:        Catch regressions in theme archives before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_theme_archives.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Test offline Theme Studio assets without changing the live desktop.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_theme_archives.py
from the repository root. Set RTD_TEST_ARCHIVES=1 to check real bundles with a
local archive reader and GTK 4. Python 3 and PyGObject are required. Tests run
unattended without sudo and use disposable homes and simulated settings.
"""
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
import theme_archives
import wallpapers
from studio import Studio
import gnome_extensions as extensions


class Settings:
    def __init__(self):
        # Initialize the in-memory desktop settings.
        self.values = {"enabled-extensions": "['unrelated', 'ubuntu-dock@ubuntu.com']",
                       "disabled-extensions": repr([extensions.USER_THEMES, "another"]),
                       "disable-user-extensions": "true"}

    def has(self, schema, key):
        # Report whether a fixture key exists.
        return True

    def get(self, schema, key):
        # Read a test setting.
        return self.values.get(key, "'original'")

    def default(self, schema, key):
        # Return the simulated desktop default.
        return "'default'"

    def check(self, schema, key, value):
        # Check the requested setting against fixture data.
        pass

    def set(self, schema, key, value):
        # Store a change in the simulated desktop.
        self.values[key] = value


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        # Prepare isolated theme archives and installation paths.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        env = patch.dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / "data"),
                         XDG_CONFIG_HOME=str(home / "config"), XDG_STATE_HOME=str(home / "state"))
        env.start()
        self.addCleanup(env.stop)
        self.library = theme_archives.Library(Studio())
        self.settings = Settings()
        self.library.engine.settings_backend = self.settings

    def test_layout_alone_preserves_other_extensions_and_undo(self):
        # Check layout alone preserves other extensions and undo.
        before = self.settings.values.copy()
        with patch.object(extensions, "ensure") as ensure, patch.object(extensions, "status", return_value=""):
            self.library.engine.apply(layout="panel")
        ensure.assert_called_once_with(self.library.engine.data, [extensions.PANEL])
        self.assertEqual(self.settings.values["enabled-extensions"], repr(["unrelated", extensions.PANEL]))
        self.assertIn(extensions.UBUNTU_DOCK, self.settings.values["disabled-extensions"])
        self.assertEqual(self.settings.values["disable-user-extensions"], "false")
        self.assertNotIn("gtk-theme", self.settings.values)
        self.library.engine.recover(undo=True)
        self.assertEqual(self.settings.values, before)

    def test_shell_only_installs_matching_theme_and_queues_activation(self):
        # Check shell only installs matching theme and queues activation.
        def unpack(filename, dest):
            # Exercise extraction into the private staging directory.
            css = dest / "Windows-95/gnome-shell/gnome-shell.css"
            css.parent.mkdir(parents=True)
            css.write_text("stage {}")
            return dest
        with patch.object(self.library, "unpack", unpack), patch.object(extensions, "ensure") as ensure, \
                patch.object(extensions, "command", return_value=""):
            self.library.prepare({"shell": "Windows-95"})
            message = self.library.engine.apply(shell="Windows-95")
        self.assertIn("Log out", message)
        self.assertIn("activation pending", message)
        self.assertNotIn("Appearance applied", message)
        ensure.assert_called_once_with(self.library.engine.data, [extensions.USER_THEMES])
        self.assertEqual(self.settings.values["name"], "'Windows-95'")
        self.assertNotIn(extensions.USER_THEMES, self.settings.values["disabled-extensions"])
        self.assertIn(extensions.UBUNTU_DOCK, self.settings.values["enabled-extensions"])
        self.assertNotIn("gtk-theme", self.settings.values)

    def test_denied_panel_activation_rolls_back_before_committing_layout(self):
        # Check denied panel activation rolls back before committing layout.
        before = self.settings.values.copy()
        engine = self.library.engine
        with patch.object(extensions, "ensure"), \
                patch.object(extensions, "status", side_effect=theme_archives.StudioError("activation denied")):
            with self.assertRaisesRegex(theme_archives.StudioError, "rolled back: activation denied"):
                engine.apply(layout="panel")
        self.assertEqual(self.settings.values, before)
        self.assertEqual(engine.prior_layout(), {})
        self.assertFalse((engine.state / "pending.json").exists())
        self.assertFalse((engine.state / "last.json").exists())

    def test_gtk4_changes_are_reversible_and_only_touch_styles(self):
        # Check GTK4 changes are reversible and only touch styles.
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
        self.assertNotIn("theme", self.settings.values)
        self.assertIn(theme.as_uri(), css.read_text())
        self.assertEqual(dark.read_text(), css.read_text())
        untouched = css.with_name("settings.ini")
        untouched.write_text("new preferences")
        engine.recover(undo=True)
        self.assertEqual(css.read_text(), "before")
        self.assertEqual(dark.readlink(), Path("gtk.css"))
        self.assertEqual(untouched.read_text(), "new preferences")
        self.assertEqual(self.settings.values["gtk-theme"], "'original'")
        self.assertNotIn("theme", self.settings.values)

    @unittest.skipUnless(shutil.which("glib-compile-resources"), "requires GLib resource compiler")
    def test_gresource_based_styles_work_without_gtk_registering_the_theme(self):
        # Check gresource based styles work without GTK registering the theme.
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

    def test_studio_is_the_only_registered_theme_app_and_has_a_bundled_icon(self):
        # Check studio is the only registered theme app and has a bundled icon.
        registries = list((theme_archives.ROOT / "modules").glob("*/*tools.json"))
        self.assertEqual(registries, [theme_archives.HERE / "tools.json"])
        tools = json.loads(registries[0].read_text())
        self.assertIn("studio.py", tools.pop("_documentation")["used_by"])
        self.assertEqual(list(tools), ["rtd-theme-studio"])
        entry = tools["rtd-theme-studio"]
        path = Path(entry["icon"])
        self.assertEqual(path, Path("Media_files/rtd-theme-studio.svg"))
        self.assertTrue((theme_archives.HERE / path).is_file())
        engine = self.library.engine
        engine.add_launcher()
        launcher = engine.data / "applications/rtd-theme-studio.desktop"
        self.assertIn(f"Icon={theme_archives.HERE.parent}/Theme-Studio/Media_files/rtd-theme-studio.svg", launcher.read_text())

    def test_selective_apply_and_undo_preserve_unrelated_files(self):
        # Check selective apply and undo preserve unrelated files.
        with patch.object(self.library, "unpack", side_effect=AssertionError("unexpected extraction")):
            self.library.engine.apply(wallpaper=str(wallpapers.rtd_directory() / "Redmond.png"))
        self.assertIn("picture-uri", self.settings.values)
        self.assertNotIn("gtk-theme", self.settings.values)
        css = self.library.engine.config / "gtk-4.0/gtk.css"
        css.parent.mkdir(parents=True)
        css.write_text("custom")
        self.library.engine.recover(undo=True)
        self.assertEqual(self.settings.values["picture-uri"], "'original'")
        self.assertEqual(css.read_text(), "custom")

    def test_invalid_archive_cannot_install(self):
        # Check invalid archive cannot install.
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            bad = folder / "test.7z"
            bad.write_bytes(b"broken")
            with self.assertRaisesRegex(theme_archives.StudioError, "Unexpected contents"):
                theme_archives.extract(bad, "invalid", folder)

    @unittest.skipUnless(os.getenv("RTD_TEST_ARCHIVES"), "set RTD_TEST_ARCHIVES=1 to unpack the release")
    @patch.object(extensions, "ensure")
    @patch.object(extensions, "status", return_value="")
    def test_offline_assets(self, status, ensure):
        # Check offline assets.

        for key, pack in self.library.catalog["packs"].items():
            with self.subTest(key=key):
                # Exercise the bundled files even on a workstation that has
                # already registered the same themes system-wide.
                with patch.object(self.library.engine, "installed", return_value={"gtk": {}, "shell": {}, "icons": {}}):
                    self.library.prepare(pack)
                self.library.engine.apply(**{k: pack[k] for k in ("gtk", "icons", "shell", "layout", "mode")})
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

    @unittest.skipUnless(os.getenv("RTD_TEST_ARCHIVES"), "set RTD_TEST_ARCHIVES=1 to unpack the release")
    def test_plasma_installer(self):
        # Check plasma installer.
        subprocess.run([theme_archives.ROOT / "plus-themes.sh", "--install-plasma"],
                       env=dict(os.environ, XDG_CURRENT_DESKTOP="KDE"), check=True)

        for name in ("RTD-Crisp", "RTD-Win11-Light", "RTD-Win11-Dark", "com.github.vinceliuice.WhiteSur"):
            self.assertTrue((self.library.engine.data / "plasma/look-and-feel" / name / "metadata.json").is_file())


if __name__ == "__main__":
    unittest.main()
