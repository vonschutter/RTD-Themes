"""Exercise the local catalog without writing to a live desktop session."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plus


class Settings:
    def __init__(self):
        self.values = {}

    def has(self, schema, key):
        return True

    def get(self, schema, key):
        return self.values.get(key, "'original'")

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

    def test_invalid_archive_cannot_install(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            bad = folder / "test.7z"
            bad.write_bytes(b"broken")
            with self.assertRaisesRegex(plus.StudioError, "Unexpected contents"):
                plus.extract(bad, "invalid", folder)

    @unittest.skipUnless(os.getenv("RTD_TEST_ARCHIVES"), "set RTD_TEST_ARCHIVES=1 to unpack the release")
    def test_offline_assets_and_plasma(self):
        for key, pack in self.library.packs():
            with self.subTest(key=key):
                self.library.apply(key)
                self.assertEqual(self.settings.values["gtk-theme"], repr(pack["gtk"]))
                self.assertEqual(self.settings.values["icon-theme"], repr(pack["icons"]))
                self.library.engine.recover(undo=True)
        self.library.install_plasma()
        for name in ("RTD-Crisp", "RTD-Win11-Light", "RTD-Win11-Dark"):
            self.assertTrue((self.library.engine.data / "plasma/look-and-feel" / name / "metadata.json").is_file())


if __name__ == "__main__":
    unittest.main()
