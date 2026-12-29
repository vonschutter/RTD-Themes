"""Check distro dependency declarations and packaged/local schema layouts."""
import os
import json
import sys
from unittest.mock import patch
import shutil
import subprocess
import tempfile
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1]
LAUNCHER = MODULE / 'rtd-theme-studio'
REPAIR = MODULE.parents[2] / 'RTD-Desktop-Admin-Tools/modules/gnome-shell-extension-installer.mod/rtd-gnome-shell-extension-installer'


sys.path.insert(0, str(MODULE))
import install_support as support


class LauncherDependencyTests(unittest.TestCase):
    def test_fedora_and_redhat_include_resource_compiler_provider(self):
        for manager in ('dnf', 'yum'):
            with self.subTest(manager=manager), patch.object(support, 'gtk_ready', return_value=True), \
                    patch.object(support.requirements, 'system_tool', side_effect=lambda n: n != 'glib-compile-resources'):
                self.assertIn('glib2-devel', support.missing_packages(manager, True))

    def test_repair_rechecks_runtime_and_resumes_original_arguments(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            script = root / LAUNCHER.name
            shutil.copy(LAUNCHER, script)
            # Exercise the actual dispatch without elevation, packages or graphical tools.
            code = r"""source "$1"
zenity() { return 0; }
theme_studio::runtime_ready() { [[ -e "$SCRIPT_DIR/repaired" ]]; }
printf '#!/bin/bash\ntouch "%s/repaired"\n' "$SCRIPT_DIR" > "$1"
exec() { printf '%s\n' "$@"; }
theme_studio::main list 'two words'
"""
            if not os.geteuid():
                self.skipTest('user launch only')
            result = subprocess.run(['bash', '-c', code, 'test', script], text=True, capture_output=True,
                                    env={'PATH': '/usr/bin:/bin', 'DISPLAY': ':test', 'HOME': work}, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines()[-2:], ['list', 'two words'])

    def test_global_schema_does_not_require_extension_local_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            extension = Path(directory) / 'extensions/user-theme@gnome-shell-extensions.gcampax.github.com'
            extension.mkdir(parents=True)
            (extension / 'metadata.json').write_text('{}')
            # Fedora puts the schema in the global source, leaving no schemas/
            # directory inside the extension. This is a valid, unrepaired layout.
            self.assertFalse(self.needs_repair(directory))

    def needs_repair(self, directory):
        uuid = support.ext.USER_THEMES
        folder = Path(directory) / 'extensions' / uuid
        if (folder / 'metadata.json').exists():
            (folder / 'metadata.json').write_text(json.dumps({'uuid': uuid, 'shell-version': ['51']}))
            (folder / 'extension.js').touch()
        with patch.object(support.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, 'name')):
            return not support.usable(folder, uuid, '51')

    @unittest.skipUnless(REPAIR.is_file(), 'requires sibling Desktop checkout')
    @unittest.skipUnless(shutil.which('glib-compile-schemas'), 'GLib tools are unavailable')
    def test_empty_directory_and_local_schema_repair_reach_healthy_state(self):
        for local_xml in (False, True):
            with self.subTest(local_xml=local_xml), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / 'extensions'
                extension = root / 'user-theme@gnome-shell-extensions.gcampax.github.com'
                schemas = extension / 'schemas'
                schemas.mkdir(parents=True)
                (extension / 'metadata.json').write_text('{}')
                if local_xml:
                    (schemas / 'org.gnome.shell.extensions.user-theme.gschema.xml').write_text(
                        '<schemalist><schema id="org.gnome.shell.extensions.user-theme" path="/org/example/test/">'
                        '<key name="name" type="s"><default>\'default\'</default></key>'
                        '</schema></schemalist>'
                    )
                self.assertTrue(self.needs_repair(directory))
                result = subprocess.run(
                    ['bash', str(REPAIR), '--repair', str(root)], text=True, capture_output=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(self.needs_repair(directory))
                self.assertEqual(schemas.exists(), local_xml)
                if local_xml:
                    self.assertTrue((schemas / 'gschemas.compiled').is_file())

    def test_missing_metadata_requires_repair(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'extensions/user-theme@gnome-shell-extensions.gcampax.github.com').mkdir(parents=True)
            self.assertTrue(self.needs_repair(directory))


if __name__ == '__main__':
    unittest.main()
