#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_gnome_extensions.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Exercise Shell discovery, activation and repair without a live Shell.
#:: Value:        Catch regressions in GNOME extensions before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_gnome_extensions.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Exercise Shell discovery, activation and repair without a live Shell.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_gnome_extensions.py.
Python 3 and PyGObject use temporary data, mocked downloads and no elevation.
"""
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gnome_extensions as ext
from studio import Settings, StudioError


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        # Prepare an isolated Shell extension tree.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.user = self.data / 'gnome-shell/extensions'
        self.system = self.data / 'system'
        mocks = [
            patch.object(ext, 'live_shell', return_value=None),
            patch.object(ext.requirements, 'confirm', return_value=True),
            patch.object(ext, 'roots', side_effect=lambda data: [data / 'gnome-shell/extensions', self.system]),
            patch.object(ext, 'shell_version', return_value='50'),
            patch.object(ext.os, 'geteuid', return_value=1000),
        ]

        for mock in mocks:
            mock.start()
            self.addCleanup(mock.stop)

    def metadata(self, uuid, version='50'):
        # Build extension metadata for a synthetic release.
        return json.dumps({'uuid': uuid, 'shell-version': [version], 'name': 'Test', 'description': 'Test'})

    def bundle(self, uuid):
        # Construct the test extension archive.
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, 'w') as archive:
            archive.writestr('metadata.json', self.metadata(uuid))
            archive.writestr('extension.js', '// Test extension')
        return payload.getvalue()

    def info(self, uuid, version='50'):
        # Return the requested extension release details.
        return json.dumps({'uuid': uuid, 'shell_version_map': {version: {'pk': 1234}}}).encode()

    def test_existing_system_extension_needs_no_download(self):
        # Check existing system extension needs no download.
        path = self.system / ext.USER_THEMES
        path.mkdir(parents=True)
        (path / 'metadata.json').write_text(self.metadata(ext.USER_THEMES))
        (path / 'extension.js').touch()
        with patch.object(ext, 'fetch', side_effect=AssertionError):
            self.assertEqual(ext.ensure(self.data, [ext.USER_THEMES]), {ext.USER_THEMES: path})

    def recovery_studio(self):
        # Prepare a Studio instance for the recovery scenario.
        studio = Mock(home=self.data / 'home', data=self.data)
        studio.settings.has.side_effect = lambda schema, key: key == 'name'
        studio.settings.setting.return_value.get_string.return_value = 'Orchis-Dark'
        css = self.data / 'themes/Orchis-Dark/gnome-shell/gnome-shell.css'
        css.parent.mkdir(parents=True)
        css.touch()
        return studio, css

    def test_shell_picker_matches_user_themes_precedence_and_mode_css(self):
        # Check shell picker matches user themes precedence and mode CSS.
        home = self.data / 'home'

        for root in (home / '.themes', self.data / 'themes', self.system / 'themes'):
            css = root / 'Shared/gnome-shell/gnome-shell.css'
            css.parent.mkdir(parents=True)
            css.touch()

        mode = self.system / 'gnome-shell/theme/Mode.css'
        mode.parent.mkdir(parents=True)
        mode.touch()
        with patch.dict(os.environ, XDG_DATA_DIRS=str(self.system)):
            found = ext.shell_inventory(home, self.data)
            self.assertEqual(found['Shared'], str(home / '.themes/Shared'))
            self.assertEqual(found['Mode'], str(mode))
            self.assertEqual(ext.shell_stylesheets(home, self.data, 'Mode'), [mode])

    def test_shell_status_distinguishes_theme_and_extension_copies(self):
        # Check shell status distinguishes theme and extension copies.
        studio, css = self.recovery_studio()
        priority = studio.home / '.themes/Orchis-Dark/gnome-shell/gnome-shell.css'
        priority.parent.mkdir(parents=True)
        priority.touch()

        for root in (self.user, self.system):
            (root / ext.USER_THEMES).mkdir(parents=True)
            (root / ext.USER_THEMES / 'extension.js').touch()

        session = Mock()
        session.call.side_effect = [{'state': 1, 'path': str(self.user / ext.USER_THEMES)}, {}]
        with patch.object(ext, 'live_shell', return_value=session), \
                patch.dict(os.environ, XDG_DATA_DIRS=str(self.system)):
            report = ext.shell_status(studio)
        self.assertEqual(report['expected_stylesheet'], str(priority))
        self.assertEqual(report['shadowed_stylesheets'], [str(css)])
        self.assertEqual(len(report['user_themes_copies']), 2)
        self.assertEqual(report['loaded_extension'], str(self.user / ext.USER_THEMES))
        self.assertTrue(report['active'])
        studio.transaction.assert_not_called()

    def test_recovery_requires_a_stylesheet_and_consent(self):
        # Check recovery requires a stylesheet and consent.
        studio, css = self.recovery_studio()
        with patch.object(ext.requirements, 'confirm', return_value=False) as confirm, \
                patch.dict(os.environ, XDG_DATA_DIRS=str(self.system)):
            with self.assertRaises(ext.requirements.Cancelled):
                ext.enable_recovery(studio)
            css.unlink()
            with self.assertRaisesRegex(ValueError, 'Select an installed'):
                ext.enable_recovery(studio)
            confirm.assert_called_once()
        self.assertFalse((self.user / ext.RECOVERY).exists())
        studio.transaction.assert_not_called()

    def test_recovery_is_user_only_and_has_no_theme_setting(self):
        # Check recovery is user only and has no theme setting.
        studio, _ = self.recovery_studio()
        studio.settings.get.return_value = "['other']"
        with patch.object(ext, 'ensure') as ensure, patch.object(ext, 'status', return_value=''):
            ext.enable_recovery(studio)
        ensure.assert_called_once_with(self.data, [ext.USER_THEMES])
        target = self.user / ext.RECOVERY
        metadata = json.loads((target / 'metadata.json').read_text())
        self.assertEqual(metadata['session-modes'], ['user'])
        self.assertNotIn('settings-schema', metadata)
        self.assertTrue((target / 'extension.js').is_file())
        studio.transaction.assert_called_once_with([
            (ext.SHELL, 'enabled-extensions', repr(['other', ext.RECOVERY, ext.USER_THEMES]))],
            required_extensions=[ext.USER_THEMES, ext.RECOVERY], success='Shell theme recovery enabled.')

    def test_recovery_preserves_an_existing_different_extension(self):
        # Check recovery preserves an existing different extension.
        studio, _ = self.recovery_studio()
        script = self.user / ext.RECOVERY / 'extension.js'
        script.parent.mkdir(parents=True)
        script.write_text('personal changes')
        with self.assertRaisesRegex(ValueError, 'Will not overwrite'):
            ext.enable_recovery(studio)
        self.assertEqual(script.read_text(), 'personal changes')
        studio.transaction.assert_not_called()

    @unittest.skipUnless(shutil.which('gnome-extensions'), 'requires GNOME extension CLI')
    def test_matching_download_upgrades_stale_user_copy_with_backup(self):
        # Check matching download upgrades stale user copy with backup.
        path = self.user / ext.PANEL
        path.mkdir(parents=True)
        (path / 'metadata.json').write_text(self.metadata(ext.PANEL, '45'))
        (path / 'example').write_text('kept')
        with patch.object(ext, 'fetch', side_effect=[self.info(ext.PANEL), self.bundle(ext.PANEL)]) as fetch:
            self.assertEqual(ext.ensure(self.data, [ext.PANEL]), {ext.PANEL: path})
            self.assertIn('pk=1160', fetch.call_args_list[0].args[0])
            self.assertIn('version_tag=1234', fetch.call_args_list[1].args[0])
        self.assertTrue((path / 'extension.js').is_file())
        self.assertEqual(next(self.data.glob('rtd-extension-backup-*/*/example')).read_text(), 'kept')

    def test_no_incompatible_or_substituted_download(self):
        # Reject incompatible releases and substituted downloads.

        for responses in ([self.info(ext.DOCK, '49')], [self.info(ext.PANEL)],
                          [self.info(ext.DOCK), self.bundle(ext.PANEL)]):
            with self.subTest(responses=len(responses)), patch.object(ext, 'fetch', side_effect=responses), \
                    patch.object(ext, 'command', side_effect=AssertionError):
                with self.assertRaisesRegex(ValueError, 'Cannot install'):
                    ext.ensure(self.data, [ext.DOCK])
                self.assertFalse((self.user / ext.DOCK).exists())

    def test_remote_install_uses_running_shell_and_verifies_files(self):
        # Check remote install uses running shell and verifies files.
        session = Mock()
        session.settings.props.settings_schema.has_key.return_value = False
        session.call.return_value = {}
        path = self.user / ext.DOCK

        def install(uuid):
            # Record the requested extension installation.
            path.mkdir(parents=True)
            (path / 'metadata.json').write_text(self.metadata(uuid))
            (path / 'extension.js').touch()

        session.install.side_effect = install
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext, 'fetch', side_effect=AssertionError):
            self.assertEqual(ext.ensure(self.data, [ext.DOCK]), {ext.DOCK: path})
            session.install.assert_called_once_with(ext.DOCK)

    def test_native_download_failure_retries_the_requested_bundle(self):
        # Check native download failure retries the requested bundle.
        session = Mock()
        session.settings.props.settings_schema.has_key.return_value = False
        session.call.return_value = {}
        session.install.side_effect = ValueError('Native installer unavailable')
        with patch.object(ext, 'live_shell', return_value=session), \
                patch.object(ext, 'install', return_value=self.user / ext.PANEL) as install:
            self.assertEqual(ext.ensure(self.data, [ext.PANEL]), {ext.PANEL: self.user / ext.PANEL})
        install.assert_called_once_with(self.data, ext.PANEL, '50')

    def test_layout_schema_is_repaired_and_checked_again(self):
        # Check layout schema is repaired and checked again.
        studio = Mock(data=self.data, settings=Mock(spec=Settings))
        studio.settings.has.side_effect = [True, False, True]
        with patch.object(ext, 'ensure'), patch.object(ext, 'install') as install:
            ext.prepare(studio, [ext.USER_THEMES, ext.DOCK])
        install.assert_called_once_with(self.data, ext.DOCK, '50')
        self.assertEqual(studio.settings.load_shell_schema.call_count, 2)
        self.assertEqual(studio.settings.has.call_args, call(*ext.SCHEMAS[ext.DOCK]))

    @unittest.skipUnless(shutil.which('glib-compile-schemas'), 'requires GLib schema compiler')
    def test_corrupt_user_schema_is_recompiled_without_downloading(self):
        # Check corrupt user schema is recompiled without downloading.
        path = self.user / ext.USER_THEMES
        schemas = path / 'schemas'
        schemas.mkdir(parents=True)
        (path / 'metadata.json').write_text(self.metadata(ext.USER_THEMES))
        (path / 'extension.js').touch()
        (schemas / 'gschemas.compiled').write_bytes(b'broken')
        (schemas / 'theme.gschema.xml').write_text(
            '<schemalist><schema id="org.gnome.shell.extensions.user-theme" path="/test/">'
            '<key name="name" type="s"><default>""</default></key></schema></schemalist>')
        with patch.object(ext, 'fetch', side_effect=AssertionError):
            self.assertEqual(ext.ensure(self.data, [ext.USER_THEMES]), {ext.USER_THEMES: path})
        self.assertTrue(ext.usable_cache(schemas, ext.USER_THEMES))

    def test_native_install_restores_activation_before_undo_snapshot(self):
        # Check native install restores activation before undo snapshot.
        session = object.__new__(ext.ShellSession)
        state = {'enabled-extensions': ['other'], 'disabled-extensions': [ext.PANEL]}
        session.settings = Mock()
        session.settings.get_strv.side_effect = lambda key: list(state[key])
        session.settings.set_strv.side_effect = lambda key, values: state.update({key: values}) or True

        session.settings.get_boolean.return_value = False

        def remote(method, uuid):
            # Serve fixture metadata in place of GNOME network requests.
            if method == 'GetExtensionInfo':
                return {'state': 1}
            self.assertEqual((method, uuid), ('InstallRemoteExtension', ext.PANEL))
            state.update({'enabled-extensions': ['other', uuid], 'disabled-extensions': []})
            return 'successful'

        session.call = remote
        session.install(ext.PANEL)
        self.assertEqual(state, {'enabled-extensions': ['other'], 'disabled-extensions': [ext.PANEL]})

    def test_cancelled_remote_install_does_not_fall_through(self):
        # Check cancelled remote install does not fall through.
        session = object.__new__(ext.ShellSession)
        session.settings = Mock()
        session.settings.props.settings_schema.has_key.return_value = False
        session.settings.get_strv.return_value = []
        session.call = Mock(side_effect=[{}, 'cancelled'])
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext, 'install', side_effect=AssertionError):
            with self.assertRaises(ext.requirements.Cancelled):
                ext.ensure(self.data, [ext.PANEL])

    def test_live_enable_verifies_state_before_reporting_success(self):
        # Check live enable verifies state before reporting success.
        session = Mock()
        session.call.side_effect = [{'state': 6}, True, {'state': 1}]
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext, 'command', side_effect=AssertionError):
            self.assertEqual(ext.status([ext.DOCK]), '')
        self.assertEqual(session.call.call_args_list, [call('GetExtensionInfo', ext.DOCK),
                         call('EnableExtension', ext.DOCK), call('GetExtensionInfo', ext.DOCK)])

    def test_enabled_but_inactive_is_retried_without_touching_active_extensions(self):
        # Check enabled but inactive is retried without touching active extensions.
        session = Mock()
        session.call.side_effect = [{'state': 1}, {'state': 2, 'enabled': True}, True,
                                    {'state': 1}, {'state': 1}]
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext.time, 'sleep'):
            self.assertEqual(ext.status([ext.USER_THEMES, ext.DOCK]), '')
        enables = [c for c in session.call.call_args_list if c.args[0] == 'EnableExtension']
        self.assertEqual(enables, [call('EnableExtension', ext.DOCK)])

    def test_failed_activation_is_not_reported_as_pending(self):
        # Check failed activation is not reported as pending.
        session = Mock()
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext, 'command', side_effect=AssertionError):
            session.call.side_effect = [{'state': 6}, False]
            with self.assertRaisesRegex(StudioError, 'refused'):
                ext.status([ext.PANEL])
            session.call.side_effect = [{'state': 3, 'error': 'bad stylesheet'}]
            with self.assertRaisesRegex(StudioError, 'bad stylesheet'):
                ext.status([ext.PANEL])
            session.call.side_effect = [{}]
            self.assertIn('activation pending', ext.status([ext.PANEL]))

    def test_cli_fallback_enables_only_inactive_registered_dependencies(self):
        # Check CLI fallback enables only inactive registered dependencies.
        responses = [ext.USER_THEMES, ext.USER_THEMES + '\n' + ext.DOCK, '', ext.USER_THEMES + '\n' + ext.DOCK]
        with patch.object(ext, 'desktop_session', return_value=True), \
                patch.object(ext, 'command', side_effect=responses) as cli:
            self.assertEqual(ext.status([ext.USER_THEMES, ext.DOCK]), '')
        self.assertEqual(cli.call_args_list[2], call('gnome-extensions', 'enable', ext.DOCK))

    def test_theme_controller_must_finish_disabling(self):
        # Check theme controller must finish disabling.
        session = Mock()
        controller = next(iter(ext.THEME_CONTROLLERS))
        session.call.side_effect = [{'state': 1}, {'state': 8}, {'state': 2}]
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext.time, 'sleep'):
            ext.wait_for_controllers([controller])
            self.assertEqual(session.call.call_count, 3)
            session.call.side_effect = None
            session.call.return_value = {'state': 1}
            with self.assertRaisesRegex(ValueError, 'did not finish disabling'):
                ext.wait_for_controllers([controller])

if __name__ == '__main__':
    unittest.main()
