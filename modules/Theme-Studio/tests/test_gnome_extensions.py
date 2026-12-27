"""Exercise missing, stale and packaged Shell dependencies without a live Shell."""
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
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

    def test_profiles_choose_only_one_layout(self):
        for profile in ('mac-dusk', 'mac-bright', 'moca-smooth', 'crisp-day', 'crisp-evening', 'win10-light', 'win10-dark'):
            with self.subTest(profile=profile):
                dependencies = ext.profile_dependencies(self.data, profile)
                self.assertIn(ext.USER_THEMES, dependencies)
                self.assertEqual(set(dependencies) & {ext.PANEL, ext.DOCK},
                                 {ext.DOCK if profile.startswith(('mac-', 'moca-')) else ext.PANEL})


if __name__ == '__main__':
    unittest.main()
