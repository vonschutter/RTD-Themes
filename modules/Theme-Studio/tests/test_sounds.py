#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_sounds.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Check sound profiles, local imports and Undo in isolated desktop accounts.
#:: Value:        Catch regressions in sounds before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_sounds.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Check sound profiles, local imports and Undo in isolated desktop accounts.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_sounds.py.
Uses Python 3, fixture settings and bundled samples; never plays audio, installs
software, writes to the real home directory or requires administrator privileges.
"""
import configparser
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import presets
import sound_themes as sounds
from studio import Studio, StudioError, launcher, HERE
from test_presets import Settings


class SoundTests(unittest.TestCase):
    def setUp(self):
        # Prepare isolated event sounds and login settings.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = self.home = Path(temp.name)
        env = patch.dict(os.environ, HOME=temp.name, XDG_DATA_HOME=str(home / 'data'),
                         XDG_CONFIG_HOME=str(home / 'config'), XDG_STATE_HOME=str(home / 'state'))
        env.start()
        self.addCleanup(env.stop)
        cache = patch.dict(os.environ, XDG_CACHE_HOME=str(home / 'cache'))
        cache.start()
        self.addCleanup(cache.stop)
        self.studio = Studio(settings=Settings())
        tool = patch.object(sounds.requirements, 'system_tool', return_value='/usr/bin/pw-play')
        tool.start()
        self.addCleanup(tool.stop)
        uid = patch.object(sounds.os, 'geteuid', return_value=1000)
        uid.start()
        self.addCleanup(uid.stop)

    def test_login_and_events_restore_together(self):
        # Check login and events restore together.
        with patch.object(sounds.requirements, 'system_tool', side_effect=[None, None, None, None, None, 'fixture']), \
                patch.object(sounds.requirements, 'require') as require:
            self.studio.apply(sounds='classic', login=True)
            require.assert_called_once_with('canberra-gtk-play')
        entry = sounds.login_entry(self.studio)
        self.assertIn('play-login', entry.read_text())
        name = self.studio.settings.get(sounds.SCHEMA, 'theme-name').strip("'")
        folder = self.studio.data / 'sounds' / name
        index = configparser.ConfigParser()
        index.read(folder / 'index.theme')
        self.assertEqual(index['Sound Theme']['Inherits'], 'freedesktop')
        self.assertEqual(index['stereo']['OutputProfile'], 'stereo')
        self.assertTrue((folder / 'stereo/desktop-login.oga').is_file())
        self.studio.recover(True)
        self.assertFalse(entry.exists())
        self.assertEqual(self.studio.settings.get(sounds.SCHEMA, 'theme-name'), "'original'")

    def test_plus_sounds_are_optional_and_undo_with_the_tint(self):
        # Check plus sounds are optional and undo with the tint.

        for chosen in (None, 'hal'):
            presets.apply(self.studio, 'plus', 'avengers', parts={'tint'}, sounds=chosen)
            name = self.studio.settings.get(sounds.SCHEMA, 'theme-name')
            self.assertEqual('RTD-hal-' in name, bool(chosen))
            self.assertEqual(sounds.login_entry(self.studio).exists(), bool(chosen))
            self.studio.recover(True)

    def test_import_only_named_regular_clips_and_reject_bad_data(self):
        # Check import only named regular clips and reject bad data.
        local = self.home / 'custom'
        local.mkdir()
        (local / 'start.wav').symlink_to(sounds.clips('classic')['desktop-login'])
        (local / 'Windows XP Error.WAV').write_bytes(b'not audio')
        self.assertEqual(set(sounds.clips('local', local)), {'dialog-error'})
        with self.assertRaises(StudioError):
            self.studio.apply(sounds='local', sound_directory=local)
        self.assertFalse((self.studio.state / 'last.json').exists())
        (local / 'Windows XP Error.WAV').write_bytes((sounds.clips('hal')['dialog-error']).read_bytes())
        name, _ = sounds.prepare(self.studio, 'local', local)
        self.assertTrue((self.studio.data / 'sounds' / name / 'stereo/dialog-error.oga').is_file())

    def test_individual_override_and_unrecognized_event(self):
        # Check individual override and unrecognized event.
        clip = sounds.clips('hal')['dialog-error']
        name, _ = sounds.prepare(self.studio, 'classic', overrides={'dialog-error': clip})
        self.assertEqual((self.studio.data / 'sounds' / name / 'stereo/dialog-error.oga').read_bytes(),
                         clip.read_bytes())
        with self.assertRaises(StudioError):
            sounds.prepare(self.studio, 'classic', overrides={'unknown': clip})

    def test_every_clip_has_a_role_and_all_looks_have_a_pairing(self):
        # Check every clip has a role and all looks have a pairing.
        collection = sounds.collection()
        self.assertEqual(len(sounds.FOLDERS), 18)
        plus = {item['id']: item['sounds'] for item in presets.plus_themes()}
        self.assertEqual(set(plus.values()), set(sounds.FOLDERS))
        self.assertEqual(plus['windows-98'], 'windows-98')
        self.assertEqual(plus['jazz'], 'musica')
        self.assertEqual(plus['horror'], 'mystery')
        self.assertEqual(plus['falling-leaves'], 'nature')
        used = set()

        for pack, folder in sounds.FOLDERS.items():
            events = sounds.clips(pack)
            self.assertEqual(set(events), set(sounds.ALIASES))
            self.assertEqual({clip.parent.name for clip in events.values()}, {folder})
            used.update(events.values())

        self.assertEqual(used, set(collection.rglob('*.ogg')))
        self.assertEqual(len(used), 296)

        for clip in used:
            self.assertEqual(sounds.read_clip(clip)[0], 'oga')

        for pack in ('win95', 'win10'):
            events = sounds.clips(pack)
            self.assertEqual(set(events), set(sounds.ALIASES))
            self.assertEqual(events['desktop-login'].name, sounds.PACKS[pack][1]['desktop-login'])

    def test_switch_removes_old_associations_without_deleting_undo_assets(self):
        # Check switch removes old associations without deleting undo assets.
        studio = self.studio
        first = 'windows-98'
        presets.apply(studio, 'plus', first, parts={'sounds'})
        pack, previous = sounds.active(studio)
        self.assertEqual(pack, first)
        self.assertTrue((previous / 'menu-click.oga').is_file())
        presets.apply(studio, 'plus', 'jazz', parts={'sounds'})
        pack, current = sounds.active(studio)
        self.assertEqual(pack, 'musica')
        self.assertNotEqual(current, previous)
        self.assertEqual({path.stem for path in current.iterdir()}, set(sounds.ALIASES))

        for event, path in sounds.clips(pack).items():
            self.assertEqual((current / f'{event}.oga').read_bytes(), path.read_bytes())

        with patch.object(sounds, 'play') as play:
            sounds.play_login(studio)
            play.assert_called_once_with(current / 'desktop-login.oga', repair=False)
        self.assertEqual(len(list(studio.config.glob('autostart/*.desktop'))), 1)
        studio.recover(True)
        self.assertEqual(sounds.active(studio), (first, previous))
        studio.apply(sounds='hal', login=True)
        self.assertFalse((sounds.active(studio)[1] / 'menu-click.oga').exists())
        sounds.reset(studio)
        self.assertIsNone(sounds.active(studio))
        self.assertFalse(sounds.login_entry(studio).exists())
        studio.recover(True)
        self.assertEqual(sounds.active(studio)[0], 'hal')

    def test_disabled_sound_checkbox_and_tint_only_preserve_audio(self):
        # Check disabled sound checkbox and tint only preserve audio.
        studio = self.studio
        studio.apply(sounds='nature', login=True)
        original = sounds.active(studio)

        for options in ({'parts': {'wallpaper'}}, {'colors': 'only'}, {'sounds': False}):
            with patch('shortcut_icons.install_fallbacks'):
                presets.apply(studio, 'plus', 'jazz', **options)
            self.assertEqual(sounds.active(studio), original)
            self.assertTrue(sounds.login_entry(studio).exists())

        studio.apply(complete=True)
        self.assertIsNone(sounds.active(studio))
        self.assertFalse(sounds.login_entry(studio).exists())
        studio.recover(True)
        self.assertEqual(sounds.active(studio), original)

    def test_existing_oem_login_is_suspended_and_undo_restores_it(self):
        # Check existing OEM login is suspended and undo restores it.
        previous = sounds.previous_entry(self.studio)
        previous.parent.mkdir(parents=True)
        helper = self.studio.data / 'rtd/startup-sound/play-startup-sound.sh'
        text = f'[Desktop Entry]\nName=RTD Startup Sound\nExec={helper}\n'
        previous.write_text(text)
        self.studio.apply(sounds='mystery', login=True)
        self.assertFalse(previous.exists())
        self.assertTrue(sounds.login_entry(self.studio).exists())
        self.studio.recover(True)
        self.assertEqual(previous.read_text(), text)
        self.assertFalse(sounds.login_entry(self.studio).exists())
        previous.write_text('personal configuration')
        with self.assertRaises(StudioError):
            self.studio.apply(sounds='science', login=True)
        self.assertEqual(previous.read_text(), 'personal configuration')

    def test_failure_after_login_setup_restores_previous_theme(self):
        # Check failure after login setup restores previous theme.
        studio = self.studio
        studio.apply(sounds='xp', login=False)
        previous = sounds.active(studio)
        original = studio.settings.set

        def fail_once(schema, key, value):
            # Interrupt one change before allowing rollback.
            if key == 'theme-name' and 'robotz' in value:
                raise StudioError('test failure')
            original(schema, key, value)

        with patch.object(studio.settings, 'set', side_effect=fail_once):
            with self.assertRaisesRegex(StudioError, 'rolled back'):
                studio.apply(sounds='robotz', login=True)
        self.assertEqual(sounds.active(studio), previous)
        self.assertFalse(sounds.login_entry(studio).exists())

    def test_login_is_quiet_when_disabled_and_never_prompts(self):
        # Check login is quiet when disabled and never prompts.
        self.studio.apply(sounds='robotz', login=True)
        self.studio.settings.set(sounds.SCHEMA, 'event-sounds', 'false')
        with patch.object(sounds, 'play', side_effect=AssertionError):
            sounds.play_login(self.studio)
        with patch.object(sounds.requirements, 'system_tool', return_value=None), \
                patch.object(sounds.requirements, 'require', side_effect=AssertionError):
            with self.assertRaises(StudioError):
                sounds.players(repair=False)

    def test_moved_studio_updates_only_exact_personal_entries(self):
        # Check moved studio updates only exact personal entries.
        root = self.home / 'opt/rtd/themes'
        old = root.parent / 'modules/Theme-Studio'
        entry = sounds.login_entry(self.studio)
        shortcut = self.studio.data / 'applications/rtd-theme-studio.desktop'

        for path in (entry, shortcut):
            path.parent.mkdir(parents=True, exist_ok=True)

        with patch.object(presets, 'ROOT', root), patch.object(sounds, 'ROOT', root):
            entry.write_text(sounds.login_text(old))
            shortcut.write_text(launcher(old))
            self.assertTrue(sounds.login_state(self.studio)['enabled'])
            self.studio.migrate_launchers()
            self.assertEqual(entry.read_text(), sounds.login_text())
            self.assertEqual(shortcut.read_text(), launcher(HERE))
            entry.write_text(sounds.login_text(old) + '# Custom')
            shortcut.write_text(launcher(old) + '# Custom')
            self.studio.migrate_launchers()
            self.assertEqual(entry.read_text(), sounds.login_text(old) + '# Custom')
            self.assertEqual(shortcut.read_text(), launcher(old) + '# Custom')

    def test_modified_login_entry_is_not_overwritten(self):
        # Check modified login entry is not overwritten.
        entry = sounds.login_entry(self.studio)
        entry.parent.mkdir(parents=True)
        entry.write_text('personal configuration')
        with self.assertRaises(StudioError):
            self.studio.apply(sounds='classic', login=False)
        self.assertEqual(entry.read_text(), 'personal configuration')
