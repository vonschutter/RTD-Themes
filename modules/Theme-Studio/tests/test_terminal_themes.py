#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_terminal_themes.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Test terminal presets, shell edits and undo in isolated accounts.
#:: Value:        Catch regressions in terminal themes before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_terminal_themes.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Test terminal presets, shell edits and undo in isolated accounts.

Run python3 -B -m unittest discover -s tests -p test_terminal_themes.py.
Requires Python 3 and Gio; optional font, shell and Starship tests detect
available tools. No user login files, package installation or sudo needed.
"""
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE))
import terminal_assets as assets
import terminal_themes as themes
from studio import Studio, StudioError
import theme_requirements as requirements


class TerminalTests(unittest.TestCase):
    def setUp(self):
        # Create disposable shell profiles and terminal settings.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / 'data'),
                         XDG_STATE_HOME=str(home / 'state'), XDG_CONFIG_HOME=str(home / 'config'),
                         XDG_CACHE_HOME=str(home / 'cache'), TERM='xterm-256color',
                         GSETTINGS_BACKEND='memory', DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
        env.start()
        self.addCleanup(env.stop)
        self.studio = Studio()
        self.rc = home / '.bashrc'
        guard = patch.object(requirements, 'confirm', side_effect=AssertionError('unexpected installation'))
        guard.start()
        self.addCleanup(guard.stop)

    @patch.object(themes, 'targets', return_value=['portable'])
    @patch.object(themes, 'default_shell', return_value='bash')
    @patch.object(assets, 'installed_fonts', return_value={'DroidSansM Nerd Font'})
    @patch.object(themes, 'prompt_code', return_value="PS1='RTD test '")
    def test_oem_preset_undo_is_scoped_to_its_own_change(self, prompt, *_):
        # Check OEM preset undo is scoped to its own change.
        preset = themes.oem_terminal
        self.rc.write_text("# existing\n")
        self.assertEqual(preset(self.studio, 'status'), 'off')
        preset(self.studio, 'on')
        self.assertEqual(preset(self.studio, 'status'), 'on')
        prompt.assert_called_once_with(self.studio, 'bash', 'titus-rounded')
        preset(self.studio, 'on')
        prompt.assert_called_once()
        with self.rc.open('a') as stream:
            stream.write('# settings added later\n')
        preset(self.studio, 'off')
        self.assertEqual(self.rc.read_text(), '# existing\n# settings added later\n')
        preset(self.studio, 'on')
        self.rc.write_text(self.rc.read_text().replace("RTD test", "personal prompt"))
        self.assertEqual(preset(self.studio, 'status'), 'off')
        preset(self.studio, 'off')
        self.assertIn('personal prompt', self.rc.read_text())
        themes.apply(self.studio, 'portable', 'bash', 'paper')
        later = self.rc.read_bytes()
        preset(self.studio, 'off')
        self.assertEqual(self.rc.read_bytes(), later)
        themes.undo(self.studio)
        self.assertIn('personal prompt', self.rc.read_text())

    def test_portable_and_prompt_undo_preserve_personal_edits(self):
        # Check portable and prompt undo preserve personal edits.
        original = b'export MY_VAR=1'
        self.rc.write_bytes(original)
        self.rc.chmod(0o640)
        themes.apply(self.studio, 'portable', 'bash', 'midnight', 'classic')
        self.assertIn(b'\\033]11;#101927', self.rc.read_bytes())
        self.assertIn(b'PS1=', self.rc.read_bytes())
        self.assertEqual(self.rc.stat().st_mode & 0o777, 0o640)
        self.assertFalse((self.studio.state / 'last.json').exists())
        self.rc.write_bytes(self.rc.read_bytes() + b'\n# personal change\n')
        themes.undo(self.studio)
        self.assertEqual(self.rc.read_bytes(), original + b'\n# personal change\n')

    def test_switch_and_remove_prompt(self):
        # Check switch and remove prompt.
        themes.apply(self.studio, 'portable', 'bash', 'moss', 'classic')
        before = self.rc.read_bytes()
        themes.apply(self.studio, 'portable', 'bash', 'paper', 'minimal')
        self.assertNotIn(b'#12211d', self.rc.read_bytes())
        self.assertEqual(self.rc.read_bytes().count(b'>>> RTD Theme Studio: prompt'), 1)
        themes.undo(self.studio)
        self.assertEqual(self.rc.read_bytes(), before)
        themes.apply(self.studio, 'portable', 'bash', prompt='remove')
        self.assertNotIn('PS1=', self.rc.read_text())
        self.assertIn('colors', self.rc.read_text())

    def test_rejects_bad_color_and_malformed_or_linked_rc(self):
        # Reject invalid colors, malformed configuration and linked startup files.

        for color in ('red', '#ff0000; echo injected', '#123'):
            with self.assertRaises(StudioError):
                themes.apply(self.studio, 'portable', 'bash', colors=[color] * 19)

        self.rc.symlink_to(self.home / 'target')
        with self.assertRaises(StudioError):
            themes.apply(self.studio, 'portable', 'bash', prompt='minimal')
        self.assertTrue(self.rc.is_symlink())
        self.rc.unlink()
        self.rc.write_text('\n# >>> RTD Theme Studio: prompt >>>\nimportant')
        with self.assertRaises(StudioError):
            themes.apply(self.studio, 'portable', 'bash', prompt='minimal')
        self.assertTrue(self.rc.read_text().endswith('important'))

    def test_declined_font_prevents_prompt_change(self):
        # Check declined font prevents prompt change.
        with patch.object(assets, 'installed_fonts', return_value=set()), \
                patch.object(requirements, 'require'), patch.object(requirements, 'confirm', return_value=False), \
                patch.object(assets, 'download', side_effect=AssertionError):
            with self.assertRaises(requirements.Cancelled):
                assets.install_font(self.studio, 'cascadia-mono')
        self.assertFalse(self.rc.exists())
        self.assertFalse((self.studio.data / 'fonts').exists())

    def test_download_digest_is_checked_before_publication(self):
        # Check download digest is checked before publication.
        payload = io.BytesIO(b'untrusted')
        payload.url = 'https://example.test/font'
        with patch('urllib.request.urlopen', return_value=payload):
            with self.assertRaisesRegex(StudioError, 'Unexpected download'):
                assets.download(payload.url, self.home / 'test.ttf', 'incorrect')
        self.assertFalse((self.home / 'test.ttf').exists())

    def test_existing_font_requires_neither_download_nor_consent(self):
        # Check existing font requires neither download nor consent.
        with patch.object(assets, 'installed_fonts', return_value={'Hack Nerd Font Mono'}), \
                patch.object(requirements, 'require'), patch.object(assets, 'unpack', side_effect=AssertionError):
            self.assertIn('Already installed', assets.install_font(self.studio, 'hack'))

    def test_titus_variants_only_change_end_caps(self):
        # Check titus variants only change end caps.
        rounded = themes.starship_config('titus-rounded')
        self.assertEqual(rounded, (MODULE / 'titus.toml').read_text())
        self.assertEqual(themes.starship_config('titus-sharp'),
                         rounded.replace('', '').replace('', ''))

        for module in ('$username', '$directory', '$git_branch', '$git_status',
                       '$nodejs', '$rust', '$docker_context', '$time'):
            self.assertIn(module, rounded)

    def test_portable_titus_offers_missing_font_before_editing_shell(self):
        # Check portable titus offers missing font before editing shell.
        with patch.object(assets, 'installed_fonts', return_value=set()), \
                patch.object(assets, 'install_font', side_effect=requirements.Cancelled('declined')) as install:
            with self.assertRaises(requirements.Cancelled):
                themes.apply(self.studio, 'portable', 'bash', prompt='titus-rounded')
        install.assert_called_once_with(self.studio, 'droid-regular')
        self.assertFalse(self.rc.exists())

    @unittest.skipUnless(shutil.which('starship') and shutil.which('git'), 'requires Starship and Git')
    @patch.object(assets, 'installed_fonts', return_value={'Hack Nerd Font Mono'})
    def test_titus_renders_context_and_switches_without_duplicate_hooks(self, _fonts):
        # Check titus renders context and switches without duplicate hooks.
        repo = self.home / 'src'
        repo.mkdir()
        subprocess.run(['git', 'init', '-q', '-b', 'preview'], cwd=repo, check=True)
        (repo / 'main.c').touch()
        subprocess.run(['git', 'add', 'main.c'], cwd=repo, check=True)
        self.rc.write_text('eval "$(starship init bash)"\n')

        for prompt, (left, right) in themes.TITUS.items():
            themes.apply(self.studio, 'portable', 'bash', prompt=prompt)
            self.assertEqual(self.rc.read_text().count('>>> RTD Theme Studio: prompt'), 1)
            result = subprocess.run(['bash', '--noprofile', '--rcfile', self.rc, '-ic', 'STARSHIP_SHELL=sh starship prompt'],
                                    cwd=repo, text=True, capture_output=True, timeout=15, check=True)
            output = re.sub(r'\x1b\[[0-9;]*m', '', result.stdout).strip()
            self.assertTrue(output.startswith(left), output)
            self.assertIn('src', output)
            self.assertIn(' preview +', output)
            self.assertRegex(output, r'\d\d:\d\d ' + right + '$')
            if prompt == 'titus-rounded':
                before = self.rc.read_bytes()

        themes.undo(self.studio)
        self.assertEqual(self.rc.read_bytes(), before)

    @unittest.skipUnless(shutil.which('starship'), 'installed Starship required')
    def test_existing_starship_config_remains_untouched(self):
        # Check existing Starship config remains untouched.
        self.studio.config.mkdir()
        original = self.studio.config / 'starship.toml'
        original.write_text('add_newline = true\n')
        self.rc.write_text('eval "$(starship init bash)"\n')
        themes.apply(self.studio, 'portable', 'bash', prompt='compact')
        result = subprocess.run(['bash', '--noprofile', '--rcfile', self.rc, '-ic',
                                 'echo "$STARSHIP_CONFIG"; echo "$PROMPT_COMMAND"; starship prompt'],
                                cwd=self.home, text=True, capture_output=True, timeout=15, check=True)
        self.assertIn('starship_precmd', result.stdout)
        self.assertIn('❯', result.stdout)
        self.assertIn(str(self.studio.assets / 'terminal'), result.stdout)
        self.assertEqual(original.read_text(), 'add_newline = true\n')
        themes.undo(self.studio)
        self.assertEqual(self.rc.read_text(), 'eval "$(starship init bash)"\n')

    def test_native_profiles_and_rollback(self):
        # Check native profiles and rollback.
        # Gio caches the backend on first import. Always use a new process.
        script = """
import terminal_themes as t
from studio import Studio
s = Studio()
for target in t.targets():
    if target == 'portable':
        continue
    base, profile, prefix = t.PROFILES[target]
    settings = t.engine(s).settings
    group = settings.setting(base)
    key = 'default-profile-uuid' if target == 'ptyxis' else 'default'
    previous = group.get_string(key)
    t.apply(s, target, 'bash', 'paper', 'classic')
    selected = group.get_string(key)
    current = settings.setting(profile + ':' + prefix + selected + '/')
    if target == 'ptyxis':
        palette = current.get_string('palette')
        data = (s.data / 'org.gnome.Ptyxis/palettes' / (palette + '.palette')).read_text()
        assert data.count('Background=#faf7ed') == 2 and data.count('Color15=') == 2
    else:
        assert current.get_string('background-color') == '#faf7ed'
        assert len(current.get_strv('palette')) == 16
        assert not current.get_boolean('use-theme-colors')
    t.undo(s)
    assert previous == group.get_string(key)
    assert not (s.home / '.bashrc').exists()
"""
        result = subprocess.run([sys.executable, '-B', '-c', script], cwd=MODULE, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(os.getenv('RTD_TEST_ARCHIVES'), 'requires the actual Nerd Font bundle')
    def test_offline_bundle_installs_all_mono_families_once(self):
        # Check offline bundle installs all mono families once.
        conf = self.home / 'fonts.conf'
        conf.write_text(f'<fontconfig><dir>{self.studio.data}/fonts</dir><cachedir>{self.home}/cache</cachedir></fontconfig>')
        with patch.dict(os.environ, FONTCONFIG_FILE=str(conf)), \
                patch.object(requirements, 'confirm', return_value=True) as consent, \
                patch.object(assets, 'download', side_effect=AssertionError), \
                patch.object(assets, 'core_fonts', side_effect=AssertionError):
            assets.install_font(self.studio, 'bundled')
            self.assertTrue({assets.FAMILIES[k] for k in assets.BUNDLED} <= assets.installed_fonts())
            assets.install_font(self.studio, 'jetbrains')
            consent.assert_called_once()
            assets.install_font(self.studio, 'droid-regular')
            self.assertIn('DroidSansM Nerd Font', assets.installed_fonts(mono=True))
            assets.install_font(self.studio, 'droid-regular')
            self.assertEqual(consent.call_count, 2)
            self.assertFalse(self.rc.exists())

    def test_core_fonts_require_interactive_approval_and_verification(self):
        # Check core fonts require interactive approval and verification.
        with patch.object(requirements, 'system_tool', side_effect=lambda name: '/usr/bin/' + name), \
                patch.object(sys.stdin, 'isatty', return_value=True), \
                patch.object(assets, 'installed_fonts', return_value=set()), \
                patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as run, \
                patch.object(requirements, 'confirm', return_value=False) as consent:
            with self.assertRaises(requirements.Cancelled):
                assets.core_fonts()
            run.assert_not_called()
            self.assertIn('licence', consent.call_args.args[0])
            consent.return_value = True
            with self.assertRaisesRegex(StudioError, 'not verified'):
                assets.core_fonts()
            self.assertEqual(run.call_args.args[0],
                             ['/usr/bin/sudo', '/usr/bin/apt-get', '--no-remove', 'install', 'ttf-mscorefonts-installer'])

    def test_partial_failure_restores_both_shell_blocks(self):
        # Check partial failure restores both shell blocks.
        self.rc.write_text('# personal\n')
        original = themes.TerminalSettings.set

        def fail(settings, schema, key, value):
            # Interrupt the requested change to exercise Undo.
            if key == 'prompt' and value:
                raise StudioError('Injected failure')
            original(settings, schema, key, value)

        with patch.object(themes.TerminalSettings, 'set', fail):
            with self.assertRaisesRegex(StudioError, 'rolled back'):
                themes.apply(self.studio, 'portable', 'bash', 'paper', 'minimal')
        self.assertEqual(self.rc.read_text(), '# personal\n')
        self.assertFalse((self.studio.state / 'terminal/pending.json').exists())
