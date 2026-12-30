"""Check sound profiles, local imports and Undo in isolated desktop accounts.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_sounds.py.
Uses Python 3, fixture settings and bundled samples; never plays audio, installs
software, writes to the real home directory or requires administrator privileges.
"""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import presets
import sound_themes as sounds
from studio import Studio, StudioError
from test_presets import Settings


class SoundTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = self.home = Path(temp.name)
        env = patch.dict(os.environ, HOME=temp.name, XDG_DATA_HOME=str(home / 'data'),
                         XDG_CONFIG_HOME=str(home / 'config'), XDG_STATE_HOME=str(home / 'state'))
        env.start()
        self.addCleanup(env.stop)
        self.studio = Studio(settings=Settings())
        uid = patch.object(sounds.os, 'geteuid', return_value=1000)
        uid.start()
        self.addCleanup(uid.stop)

    def test_login_and_events_restore_together(self):
        with patch.object(sounds.requirements, 'require') as require:
            self.studio.apply(sounds='classic', login=True)
            require.assert_called_once_with('canberra-gtk-play')
        entry = sounds.login_entry(self.studio)
        self.assertIn('--id=desktop-login', entry.read_text())
        name = self.studio.settings.get(sounds.SCHEMA, 'theme-name').strip("'")
        folder = self.studio.data / 'sounds' / name
        self.assertIn('Inherits=freedesktop', (folder / 'index.theme').read_text())
        self.assertTrue((folder / 'stereo/desktop-login.oga').is_file())
        self.studio.recover(True)
        self.assertFalse(entry.exists())
        self.assertEqual(self.studio.settings.get(sounds.SCHEMA, 'theme-name'), "'original'")

    def test_plus_sounds_are_optional_and_undo_with_the_tint(self):
        for chosen in (None, 'hal'):
            presets.apply(self.studio, 'plus', 'avengers', parts={'tint'}, sounds=chosen)
            name = self.studio.settings.get(sounds.SCHEMA, 'theme-name')
            self.assertEqual('RTD-hal-' in name, bool(chosen))
            self.assertFalse(sounds.login_entry(self.studio).exists())
            self.studio.recover(True)

    def test_import_only_named_regular_clips_and_reject_bad_data(self):
        local = self.home / 'custom'
        local.mkdir()
        (local / 'start.wav').symlink_to(sounds.ROOT / 'sound/Logon.ogg')
        (local / 'Windows XP Error.WAV').write_bytes(b'not audio')
        self.assertEqual(set(sounds.clips('local', local)), {'dialog-error'})
        with self.assertRaises(StudioError):
            self.studio.apply(sounds='local', sound_directory=local)
        self.assertFalse((self.studio.state / 'last.json').exists())
        (local / 'Windows XP Error.WAV').write_bytes((sounds.ROOT / 'sound/HAL-Sorry.ogg').read_bytes())
        name, _ = sounds.prepare(self.studio, 'local', local)
        self.assertTrue((self.studio.data / 'sounds' / name / 'stereo/dialog-error.oga').is_file())

    def test_individual_override_and_unrecognized_event(self):
        clip = sounds.ROOT / 'sound/HAL-Sorry.ogg'
        name, _ = sounds.prepare(self.studio, 'classic', overrides={'dialog-error': clip})
        self.assertEqual((self.studio.data / 'sounds' / name / 'stereo/dialog-error.oga').read_bytes(),
                         clip.read_bytes())
        with self.assertRaises(StudioError):
            sounds.prepare(self.studio, 'classic', overrides={'unknown': clip})

    def test_modified_login_entry_is_not_overwritten(self):
        entry = sounds.login_entry(self.studio)
        entry.parent.mkdir(parents=True)
        entry.write_text('personal configuration')
        with self.assertRaises(StudioError):
            self.studio.apply(sounds='classic', login=False)
        self.assertEqual(entry.read_text(), 'personal configuration')
