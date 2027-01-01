#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_install_support.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Test desktop and audio provisioning without installing any packages.
#:: Value:        Catch regressions in install support before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_install_support.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Test desktop and audio provisioning without installing any packages.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_install_support.py.
Requires Python 3 and GLib. No elevation, user prompts or network access.
"""
import io
import json
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import install_support as support

ext = support.ext


class ProvisionTests(unittest.TestCase):
    def setUp(self):
        # Prepare a simulated host package environment.

        for target, name, value in (
            (support, 'compatibility_packages', []),
            (support, 'gtk_ready', True),
            (support.ext, 'shell_version', '51'),
            (support.os, 'geteuid', 0),
        ):
            mock = patch.object(target, name, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)

    def test_gnome_reuses_a_player_and_other_desktops_skip_audio_provisioning(self):
        # Check GNOME reuses a player and other desktops skip audio provisioning.

        for names in (set(), {'pw-play'}, {'paplay'}, {'canberra-gtk-play'}):
            def available(name):
                # Report the fixture’s available tools.
                return name if name in names or name not in ('pw-play', 'paplay', 'canberra-gtk-play') else None
            with patch.object(support.requirements, 'system_tool', side_effect=available):
                self.assertEqual(support.missing_packages('apt-get', True), [] if names else ['pulseaudio-utils'])
                self.assertEqual(support.missing_packages('apt-get', False), [])

    def test_offline_renderer_dependency_and_apps_menu(self):
        self.assertIn(ext.APPS_MENU, support.EXTENSIONS)
        with patch.object(support.requirements, 'system_tool', return_value=True), \
                patch.object(support.requirements, 'available', return_value=False):
            self.assertEqual(support.missing_packages('apt-get', True), ['python3-pil'])
            self.assertEqual(support.missing_packages('pacman', False), ['python-pillow'])

    def test_build_tool_packages_share_the_runtime_mapping(self):
        # Check build tool packages share the runtime mapping.
        with patch.object(support.requirements, 'system_tool', side_effect=lambda name:
                          None if name in ('sassc', 'glib-compile-resources', 'glib-compile-schemas', 'xmllint') else name):

            for manager, resource, schema, xml in [
                ('apt-get', 'libglib2.0-dev-bin', 'libglib2.0-bin', 'libxml2-utils'),
                ('dnf', 'glib2-devel', 'glib2', 'libxml2'),
                ('zypper', 'glib2-devel', 'glib2-tools', 'libxml2-tools'),
                ('pacman', 'glib2', 'glib2', 'libxml2'),
            ]:
                packages = support.missing_packages(manager, True)
                self.assertEqual(set(packages), {'sassc', resource, schema, xml})
                self.assertEqual(len(packages), len(set(packages)))

    def test_reader_falls_back_when_first_provider_unavailable(self):
        # Check reader falls back when first provider unavailable.
        with patch.object(support.requirements, 'system_tool', return_value=True), \
                patch.object(support, 'install_packages', side_effect=[False, True]) as install:
            support.install_reader(ask=False)
            self.assertEqual([call.args[1] for call in install.call_args_list],
                             [['libarchive-tools'], ['gir1.2-gnomeautoar-0.1']])

    def test_non_gnome_never_installs_a_shell(self):
        # Check non GNOME never installs a shell.
        with patch.object(support.requirements, 'system_tool', side_effect=lambda name:
                          None if name == 'gnome-shell' else name), \
                patch.object(support, 'ready', side_effect=AssertionError), \
                patch.object(support, 'install_packages', side_effect=AssertionError):
            support.prepare()
            ext.shell_version.assert_not_called()

    def test_no_changes_when_ready(self):
        # Keep a fully provisioned system unchanged.
        with patch.object(support.requirements, 'system_tool', return_value=True), \
                patch.object(support, 'ready', return_value=True), \
                patch.object(support, 'fetch', side_effect=AssertionError), \
                patch.object(support, 'install_packages', side_effect=AssertionError):
            support.prepare()

    def test_check_does_not_download_or_install(self):
        # Check check does not download or install.
        with patch.object(support.requirements, 'system_tool', return_value=True), \
                patch.object(support, 'ready', return_value=False), \
                patch.object(support, 'install_packages', side_effect=AssertionError), \
                patch.object(support, 'fetch', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                support.prepare(check=True)

    def test_native_first_then_fetch_only_missing_extension(self):
        # Check native first then fetch only missing extension.
        ready = {ext.DOCK, ext.APPS_MENU}

        def install(manager, packages):
            # Simulate package installation and update availability.
            if packages == ['gnome-shell-extension-user-theme']:
                ready.add(ext.USER_THEMES)
            return True

        with patch.object(support.requirements, 'system_tool', return_value=True), \
                patch.object(support, 'ready', side_effect=lambda uuid, version: uuid in ready), \
                patch.object(support, 'available', side_effect=lambda manager, pkg: pkg.endswith('user-theme')), \
                patch.object(support, 'install_packages', side_effect=install) as native, \
                patch.object(support, 'install_extension') as fallback:
            support.prepare()
            native.assert_called_once_with('apt-get', ['gnome-shell-extension-user-theme'])
            fallback.assert_called_once_with(ext.PANEL, '51')

    def test_successful_command_does_not_mask_failed_package_install(self):
        # Check successful command does not mask failed package install.
        with patch.object(support.requirements, 'system_tool', return_value=True), \
                patch.object(support, 'ready', return_value=True), \
                patch.object(support, 'missing_packages', return_value=['sassc']), \
                patch.object(support, 'install_packages', return_value=True):
            with self.assertRaisesRegex(ValueError, 'sassc'):
                support.prepare()


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        # Prepare disposable GNOME extension sources.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        mock = patch.object(support, 'LOCAL', self.root / 'extensions')
        mock.start()
        self.addCleanup(mock.stop)

    def bundle(self, uuid, version='51', extra=None):
        # Build an extension archive for the installation test.
        data = io.BytesIO()
        schema, key = ext.SCHEMAS[uuid]
        with zipfile.ZipFile(data, 'w') as archive:
            archive.writestr('metadata.json', json.dumps({'uuid': uuid, 'shell-version': [version]}))
            archive.writestr('extension.js', '// fixture')
            archive.writestr(f'schemas/{schema}.gschema.xml',
                             f'<schemalist><schema id="{schema}" path="/test/">'
                             f'<key name="{key}" type="s"><default>\'x\'</default></key></schema></schemalist>')
            if extra:
                archive.writestr(extra, 'unsafe')
        return data.getvalue()

    def test_rejects_escape_and_symlink(self):
        # Reject paths outside staging and unsafe links.
        link = zipfile.ZipInfo('link')
        link.external_attr = (stat.S_IFLNK | 0o777) << 16

        for n, unsafe in enumerate(('../escape', '/absolute', link)):
            dest = self.root / str(n)
            dest.mkdir()
            with self.assertRaisesRegex(ValueError, 'Unsafe'):
                support.unpack(self.bundle(ext.PANEL, extra=unsafe), dest, ext.PANEL, '51')

        self.assertFalse((self.root / 'escape').exists())

    def test_never_overwrites_an_unmanaged_directory(self):
        # Preserve pre-existing directories that Studio does not own.
        dest = support.LOCAL / ext.DOCK
        dest.mkdir(parents=True)
        (dest / 'mine').write_text('keep')
        with patch.object(support, 'fetch', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'Preserving'):
                support.install_extension(ext.DOCK, '51')
        self.assertEqual((dest / 'mine').read_text(), 'keep')

    def test_unavailable_version_is_not_substituted(self):
        # Check unavailable version is not substituted.
        info = {'uuid': ext.DOCK, 'shell_version_map': {'50': {'pk': 123}}}
        with patch.object(support, 'fetch', return_value=json.dumps(info)) as fetch:
            with self.assertRaisesRegex(ValueError, 'No release'):
                support.install_extension(ext.DOCK, '51')
            self.assertEqual(fetch.call_count, 1)
        self.assertFalse((support.LOCAL / ext.DOCK).exists())

    @unittest.skipUnless(shutil.which('glib-compile-schemas'), 'requires GLib schema compiler')
    def test_real_schema_verification_and_failed_upgrade_preserves_prior_version(self):
        # Check real schema verification and failed upgrade preserves prior version.

        for uuid in support.EXTENSIONS:
            info = json.dumps({'uuid': uuid, 'shell_version_map': {'51': {'pk': 321}}})
            with patch.object(support, 'fetch', side_effect=[info, self.bundle(uuid)]):
                support.install_extension(uuid, '51')
            self.assertTrue(support.usable(support.LOCAL / uuid, uuid, '51'))
            with patch.object(support, 'fetch', side_effect=[info, self.bundle(uuid, '49')]):
                with self.assertRaisesRegex(ValueError, 'Wrong extension'):
                    support.install_extension(uuid, '51')
            self.assertTrue(support.usable(support.LOCAL / uuid, uuid, '51'))


if __name__ == '__main__':
    unittest.main()
