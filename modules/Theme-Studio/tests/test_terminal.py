#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_terminal.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Check the legacy OEM switches without changing the workstation.
#:: Value:        Protect existing terminal settings during OEM setup.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_terminal.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Check the legacy OEM switches without changing the workstation.

Run python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_terminal.py.
Requires Bash and Python 3; RTD_TEST_ARCHIVES=1 also uses Fontconfig and an
archive reader in a temporary home. No real elevation, shell edits or downloads.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'modules/Theme-Studio'))
import terminal_assets
import theme_archives


class TerminalTests(unittest.TestCase):
    def setUp(self):
        # Prepare the terminal switch fixture without changing live settings.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def test_catalog_notes_are_not_installable_fonts(self):
        # The picker and the download allowlist must contain only real font IDs.
        self.assertNotIn('_documentation', terminal_assets.FAMILIES)
        self.assertNotIn('_documentation', terminal_assets.FONTS)
        self.assertIn('cascadia-code', terminal_assets.FAMILIES)

    def test_terminal_aliases_dispatch_fonts_first_and_stop_on_failure(self):
        # Check terminal aliases dispatch fonts first and stop on failure.
        if not os.geteuid():
            self.skipTest('requires unprivileged dispatch')
        # Intercept elevation and always fail it. No user prompt should run.
        sudo = self.home / 'sudo'
        sudo.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\nexit 19\n')
        sudo.chmod(0o755)

        for option in ('--bash', '--term', '--terminal', '--all', '--fonts'):
            with self.subTest(option=option):
                result = subprocess.run(['bash', ROOT / 'plus-themes.sh', option], capture_output=True,
                                        text=True, env=dict(os.environ, PATH=f'{self.home}:/usr/bin:/bin'))
                self.assertEqual(result.returncode, 19, result.stderr)
                calls = [v for v in result.stdout.splitlines() if v in ('fonts', 'starship')]
                self.assertEqual(calls, ['fonts'] if option == '--fonts' else ['fonts', 'starship'])

    def test_unknown_arguments_never_trigger_auto_install(self):
        # Check unknown arguments never trigger auto install.
        result = subprocess.run(['bash', ROOT / 'plus-themes.sh', '--fonts', '--other'], capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_shared_files_do_not_overwrite_local_content(self):
        # Check shared files do not overwrite local content.
        source, target = self.home / 'source', self.home / 'target'
        source.write_bytes(b'new')
        target.write_bytes(b'personal')
        with self.assertRaises(theme_archives.StudioError):
            theme_archives.publish_file(source, target)
        self.assertEqual(target.read_bytes(), b'personal')

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'requires the bundled fonts and Fontconfig')
    def test_starship_sees_real_fonts(self):
        # Check Starship sees real fonts.
        config = self.home / 'fonts.conf'
        fonts = self.home / 'fonts'
        config.write_text(f'<fontconfig><dir>{fonts}</dir><cachedir>{self.home}/cache</cachedir></fontconfig>')
        with patch.dict(os.environ, HOME=str(self.home), FONTCONFIG_FILE=str(config)):
            terminal_assets.install_shared_fonts(fonts)
            self.assertTrue({'SauceCodePro Nerd Font', 'FiraCode Nerd Font'} <= terminal_assets.installed_fonts())
            self.assertFalse(list(fonts.rglob('*.sh')))
            if sys.platform == 'linux' and os.uname().machine == 'x86_64':
                original = shutil.which
                with patch.object(shutil, 'which', side_effect=lambda n: None if n == 'starship' else original(n)):
                    terminal_assets.install_shared_starship(self.home / 'bin')
                self.assertTrue(os.access(self.home / 'bin/starship', os.X_OK))
                self.assertFalse((self.home / '.bashrc').exists())
