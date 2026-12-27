"""Exercise missing, stale and packaged Shell dependencies without a live Shell."""
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gnome_extensions as ext


class ExtensionTests(unittest.TestCase):
    def setUp(self):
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
        return json.dumps({'uuid': uuid, 'shell-version': [version], 'name': 'Test', 'description': 'Test'})

    def bundle(self, uuid):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, 'w') as archive:
            archive.writestr('metadata.json', self.metadata(uuid))
            archive.writestr('extension.js', '// Test extension')
        return payload.getvalue()

    def info(self, uuid, version='50'):
        return json.dumps({'uuid': uuid, 'shell_version_map': {version: {'pk': 1234}}}).encode()

    def test_existing_system_extension_needs_no_download(self):
        path = self.system / ext.USER_THEMES
        path.mkdir(parents=True)
        (path / 'metadata.json').write_text(self.metadata(ext.USER_THEMES))
        (path / 'extension.js').touch()
        with patch.object(ext, 'fetch', side_effect=AssertionError):
            self.assertEqual(ext.ensure(self.data, [ext.USER_THEMES]), {ext.USER_THEMES: path})

    @unittest.skipUnless(shutil.which('gnome-extensions'), 'requires GNOME extension CLI')
    def test_matching_download_upgrades_stale_user_copy_with_backup(self):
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
        for responses in ([self.info(ext.DOCK, '49')], [self.info(ext.PANEL)],
                          [self.info(ext.DOCK), self.bundle(ext.PANEL)]):
            with self.subTest(responses=len(responses)), patch.object(ext, 'fetch', side_effect=responses), \
                    patch.object(ext, 'command', side_effect=AssertionError):
                with self.assertRaisesRegex(ValueError, 'Cannot install'):
                    ext.ensure(self.data, [ext.DOCK])
                self.assertFalse((self.user / ext.DOCK).exists())

    def test_remote_install_uses_running_shell_and_verifies_files(self):
        session = Mock()
        session.settings.props.settings_schema.has_key.return_value = False
        session.call.return_value = {}
        path = self.user / ext.DOCK

        def install(uuid):
            path.mkdir(parents=True)
            (path / 'metadata.json').write_text(self.metadata(uuid))
            (path / 'extension.js').touch()

        session.install.side_effect = install
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext, 'fetch', side_effect=AssertionError):
            self.assertEqual(ext.ensure(self.data, [ext.DOCK]), {ext.DOCK: path})
            session.install.assert_called_once_with(ext.DOCK)

    def test_native_install_restores_activation_before_undo_snapshot(self):
        session = object.__new__(ext.ShellSession)
        state = {'enabled-extensions': ['other'], 'disabled-extensions': [ext.PANEL]}
        session.settings = Mock()
        session.settings.get_strv.side_effect = lambda key: list(state[key])
        session.settings.set_strv.side_effect = lambda key, values: state.update({key: values}) or True

        session.settings.get_boolean.return_value = False

        def remote(method, uuid):
            if method == 'GetExtensionInfo':
                return {'state': 1}
            self.assertEqual((method, uuid), ('InstallRemoteExtension', ext.PANEL))
            state.update({'enabled-extensions': ['other', uuid], 'disabled-extensions': []})
            return 'successful'

        session.call = remote
        session.install(ext.PANEL)
        self.assertEqual(state, {'enabled-extensions': ['other'], 'disabled-extensions': [ext.PANEL]})

    def test_cancelled_remote_install_does_not_fall_through(self):
        session = object.__new__(ext.ShellSession)
        session.settings = Mock()
        session.settings.props.settings_schema.has_key.return_value = False
        session.settings.get_strv.return_value = []
        session.call = Mock(side_effect=[{}, 'cancelled'])
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext, 'install', side_effect=AssertionError):
            with self.assertRaises(ext.requirements.Cancelled):
                ext.ensure(self.data, [ext.PANEL])

    def test_live_enable_verifies_state_before_reporting_success(self):
        session = Mock()
        session.call.side_effect = [{'state': 6}, True, {'state': 1}]
        with patch.object(ext, 'live_shell', return_value=session), patch.object(ext, 'command', side_effect=AssertionError):
            self.assertEqual(ext.status([ext.DOCK]), '')
        self.assertEqual(session.call.call_args_list, [call('GetExtensionInfo', ext.DOCK),
                         call('EnableExtension', ext.DOCK), call('GetExtensionInfo', ext.DOCK)])

    def test_profiles_choose_only_one_layout(self):
        for profile in ('mac-dusk', 'mac-bright', 'moca-smooth', 'crisp-day', 'crisp-evening', 'win10-light', 'win10-dark'):
            with self.subTest(profile=profile):
                dependencies = ext.profile_dependencies(self.data, profile)
                self.assertIn(ext.USER_THEMES, dependencies)
                self.assertEqual(set(dependencies) & {ext.PANEL, ext.DOCK},
                                 {ext.DOCK if profile.startswith(('mac-', 'moca-')) else ext.PANEL})


if __name__ == '__main__':
    unittest.main()
