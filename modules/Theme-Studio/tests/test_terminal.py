"""Test the legacy terminal installer without sudo or changes to shell profiles."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = (ROOT / 'plus-themes.sh').read_text()
# Load definitions only: skip the privileged entry point and system directories.
FUNCTIONS = SCRIPT[SCRIPT.index('theme::tmp_base ()'):SCRIPT.index('main "$*"')]
FUNCTIONS = FUNCTIONS.replace('theme::install_nerd_fonts /usr/local/share/fonts/NerdFonts',
                              'theme::install_nerd_fonts "$HOME/fonts"')


class TerminalTests(unittest.TestCase):
    def run_installer(self, option, setup):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, _my_scriptdir=str(ROOT), _LOGFILE=home + '/log',
                       RTD_THEME_TMPDIR=home + '/stage', FONTCONFIG_FILE=home + '/fonts.conf',
                       TERMUITXT='nocolor')
            Path(home, 'fonts.conf').write_text(
                f'<fontconfig><dir>{home}/fonts</dir><cachedir>{home}/cache</cachedir></fontconfig>')
            return subprocess.run(['bash', '-c', FUNCTIONS + setup + '\nmain "$1"', 'test', option],
                                  env=env, capture_output=True, text=True, timeout=120)

    def test_terminal_aliases_install_fonts_first(self):
        for option in ('--bash', '--term', '--terminal', '--all', '--fonts'):
            with self.subTest(option=option):
                result = self.run_installer(option, 'theme::add_global() { echo "$1"; }')
                self.assertEqual(result.returncode, 0, result.stderr)
                calls = [line for line in result.stdout.splitlines() if line in ('--font', '--bash')]
                self.assertEqual(calls, ['--font'] if option == '--fonts' else ['--font', '--bash'])

    def test_failed_font_install_stops_starship(self):
        result = self.run_installer('--terminal', 'theme::add_global() { echo "$1"; return 1; }')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), '--font')

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'requires the bundled fonts and Fontconfig')
    def test_starship_sees_real_fonts(self):
        # Replace only the Starship package invocation, never run its installer.
        result = self.run_installer('--terminal', r'''
bash() {
    [[ "$PWD" == */starship-bash-theme && "$1" == ./run.sh ]] || return 1
    fc-list -f '%{family}\n' | grep -F 'SauceCodePro Nerd Font' || return 1
    fc-list -f '%{family}\n' | grep -F 'FiraCode Nerd Font'
}
''')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('SauceCodePro Nerd Font', result.stdout)
        self.assertIn('FiraCode Nerd Font', result.stdout)


if __name__ == '__main__':
    unittest.main()
