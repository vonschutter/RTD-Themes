#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  terminal_themes.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Reversible per-user terminal profiles and prompts, independent of OS looks.
#:: Value:        Restore the previous shell settings independently of desktop changes.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio oem-terminal status
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Reversible per-user terminal profiles and prompts, independent of OS looks.

Use rtd-theme-studio apply-terminal --palette midnight --prompt classic or
rtd-theme-studio oem-terminal on|off|status. The OEM switch uses the same
verified assets and transaction as manual changes, protecting later edits.
Requires Python 3, Gio, a supported shell and the Studio asset helpers.
Run without sudo. Unattended requests follow Studio's dependency policy.
"""
import hashlib
import os
from pathlib import Path
import re
import shlex
import stat
import tempfile
import uuid

from studio import Settings, Studio, StudioError, quote, run
import terminal_assets as assets
import theme_requirements as requirements

# Background, foreground, cursor, then ANSI 0–15. All emitters use this order.
PALETTES = {
    'midnight': '101927 dce9ff 6ae9c4 192537 f77789 65dfa8 f5d37b 76adff bd99ff 59d9ed c6d3e6 63758f ff9ca9 90f4c9 fce6a7 99c8ff d8bcff 8df2ff ffffff',
    'copper': '281b1a f5e4d4 f4ae65 2b2021 eb6f62 b4c883 e99f5c 86aec7 cb93ae 82c4ae d5c2ae 8e7768 ff9383 d4e79c ffc584 a3d0ea f4b2d0 a2e7d4 fff6ec',
    'moss': '12211d d6edd3 b8e887 172e27 f88776 95d986 e4bb68 82bcce c6a6e2 65cbac c4dfd6 638577 ffa999 caf09e f6d088 a9d5e0 e1c4f6 8aebc8 f2fff3',
    'violet': '201833 ece2ff f694db 271e40 f87493 86d9a8 eac27c 96adff c596fa 70d5ec dfd5f3 80719b fba7bd b7f3c3 f6d79e bacaff e2b2ff aaf4f5 fdf8ff',
    'paper': 'faf7ed 353c48 0758a8 303844 aa2736 246838 945316 1456a8 814792 146467 d6d3cc 616a73 c23543 267d51 a16817 256cc0 a25291 19787c ffffff',
    'gnome-dark': '1c1c1f ffffff ffffff 241f31 c01c28 2ec27e f5c211 1e78e4 9841bb 0ab9dc c0bfbc 5e5c64 ed333b 57e389 f8e45c 51a1ff c061cb 4fd2fd f6f5f4',
    'classic': '000000 c0c0c0 ffffff 000000 800000 008000 808000 000080 800080 008080 c0c0c0 808080 ff0000 00ff00 ffff00 0000ff ff00ff 00ffff ffffff',
}
PALETTES = {key: ['#' + c for c in value.split()] for key, value in PALETTES.items()}
TITUS = {'titus-rounded': ('', ''), 'titus-sharp': ('', '')}
PROMPTS = {'keep': 'Keep current', 'starship': 'Starship · Developer', 'compact': 'Starship · Compact',
           'titus-rounded': 'Starship · Titus Rounded', 'titus-sharp': 'Starship · Titus Sharp',
           'classic': 'Classic user@host', 'minimal': 'Minimal path', 'remove': 'Remove Studio prompt'}
TARGETS = {'ptyxis': 'Ptyxis', 'gnome-terminal': 'GNOME Terminal', 'tilix': 'Tilix',
           'portable': 'Other terminal · shell colors (OSC)'}
# List schema, profile schema and relocatable path prefix.
PROFILES = {
    'ptyxis': ('org.gnome.Ptyxis', 'org.gnome.Ptyxis.Profile', '/org/gnome/Ptyxis/Profiles/'),
    'gnome-terminal': ('org.gnome.Terminal.ProfilesList', 'org.gnome.Terminal.Legacy.Profile',
                       '/org/gnome/terminal/legacy/profiles:/:'),
    'tilix': ('com.gexperts.Tilix.ProfilesList', 'com.gexperts.Tilix.Profile', '/com/gexperts/Tilix/profiles/'),
}
SHELLS = {'bash': '.bashrc', 'zsh': '.zshrc'}


def targets():
    """Discover the terminal profiles affected by this operation."""
    from gi.repository import Gio
    source = Gio.SettingsSchemaSource.get_default()
    result = [name for name, (base, profile, _) in PROFILES.items()
              if source and source.lookup(base, True) and source.lookup(profile, True)]
    default = Path('/usr/bin/x-terminal-emulator').resolve().name
    result.sort(key=lambda name: name not in default)
    return [*result, 'portable']


def default_shell():
    """Determine the account’s login shell."""
    return 'zsh' if Path(os.getenv('SHELL', '')).name == 'zsh' else 'bash'


def startup_file(studio, shell):
    """Locate the shell startup file to edit."""
    if shell == 'zsh' and os.getenv('ZDOTDIR'):
        return Path(os.environ['ZDOTDIR']) / '.zshrc'
    return studio.home / SHELLS[shell]


def validate(colors):
    """Reject unsupported palette or prompt selections."""
    if len(colors) != 19 or not all(re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in colors):
        raise StudioError('Choose a background, foreground, cursor and 16 ANSI colors in #RRGGBB format.')
    if colors[0].lower() == colors[1].lower():
        raise StudioError('Choose different foreground and background colors.')


def asset(studio, directory, suffix, contents):
    """Content-addressed files stay valid for previous profiles and Undo."""
    name = 'RTD-' + hashlib.sha256(contents.encode()).hexdigest()[:16]
    path = studio.safe(directory / (name + suffix))
    contents = contents.replace('@NAME@', name)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise StudioError(f'Refusing to overwrite a link: {path}')
    try:
        with path.open('x') as out:
            out.write(contents)
    except FileExistsError:
        if path.read_text() != contents:
            raise StudioError(f'Modified Studio asset: {path}. Move it aside and retry.')
    return path


def profile_changes(studio, target, colors, font, size):
    """Build the settings changes for a terminal profile."""
    base, profile, prefix = PROFILES[target]
    settings = studio.settings
    is_ptyxis = target == 'ptyxis'
    default, profiles = ('default-profile-uuid', 'profile-uuids') if is_ptyxis else ('default', 'list')
    if not settings.has(base, default):
        raise StudioError(f'No {TARGETS[target]} profile schema. Install its native desktop package or select shell colors.')
    group = settings.setting(base)
    ids = list(group.get_strv(profiles))
    current = group.get_string(default)
    selected = current if current in ids else (ids[0] if ids else current)
    changes = []
    if not selected:
        selected = uuid.uuid4().hex if is_ptyxis else str(uuid.uuid4())
    if not re.fullmatch(r'[0-9a-fA-F]{32}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}', selected):
        raise StudioError('Invalid terminal profile ID. Choose a default profile in the terminal and retry.')
    schema = f'{profile}:{prefix}{selected}/'
    if colors:
        bg, fg, cursor, *ansi = colors
        if is_ptyxis:
            body = f'Background={bg}\nForeground={fg}\nCursor={cursor}\n'
            if colors == PALETTES['gnome-dark']:
                body += 'TitlebarBackground=#2e2e32\nTitlebarForeground=#ffffff\n'
            body += ''.join(f'Color{i}={color}\n' for i, color in enumerate(ansi))
            contents = f'[Palette]\nName=@NAME@\nUseSystemAccent=false\n\n[Light]\n{body}\n[Dark]\n{body}'
            path = asset(studio, studio.data / 'org.gnome.Ptyxis/palettes', '.palette', contents)
            changes.append((schema, 'palette', quote(path.stem)))
        else:
            changes.extend((schema, k, v) for k, v in (
                ('use-theme-colors', 'false'), ('background-color', quote(bg)),
                ('foreground-color', quote(fg)), ('palette', repr(ansi)),
                ('cursor-background-color', quote(cursor)), ('cursor-foreground-color', quote(bg)),
                ('cursor-colors-set', 'true')))
    if font:
        font_schema = base if is_ptyxis else schema
        changes += [(font_schema, 'font-name' if is_ptyxis else 'font', quote(f'{font} {size}')),
                    (font_schema, 'use-system-font', 'false')]
    if selected not in ids:
        changes.append((base, profiles, repr([*ids, selected])))
    if selected != current:
        changes.append((base, default, quote(selected)))
    return changes


def starship_config(prompt):
    """Render Starship configuration for the chosen prompt."""
    if prompt in TITUS:
        # Keep the bundled Chris Titus-inspired config intact, including
        # conditional runtime, Git, Docker and time modules.
        source = (Path(__file__).parent / 'titus.toml').read_text(encoding='utf-8')
        left, right = TITUS[prompt]
        return source.replace('', left).replace('', right)
    fmt = '$directory$character' if prompt == 'compact' else '$username$hostname$directory$git_branch$git_status$cmd_duration$line_break$character'
    return f'''format = "{fmt}"
add_newline = false
[username]
show_always = true
format = "[$user]($style)"
style_user = "bold green"
[hostname]
ssh_only = false
format = "[@$hostname](cyan) "
[directory]
style = "bold blue"
truncation_length = 3
[git_branch]
symbol = "git:"
style = "purple"
[character]
success_symbol = "[❯](bold green)"
error_symbol = "[❯](bold red)"
'''


def prompt_code(studio, shell, prompt):
    """Render the selected shell prompt initialization."""
    if prompt == 'remove':
        return None
    if prompt in ('starship', 'compact') or prompt in TITUS:
        executable = assets.starship(studio)
        config = asset(studio, studio.assets / 'terminal', '.toml', starship_config(prompt))
        run([executable, 'init', shell])
        run([executable, 'prompt'], cwd=studio.home, env={**os.environ, 'TERM': 'xterm-256color', 'STARSHIP_CONFIG': str(config)})
        test = ('declare -F starship_precmd >/dev/null' if shell == 'bash'
                else '(( $+functions[prompt_starship_precmd] ))')
        binary = shlex.quote(executable)
        return (f'export STARSHIP_CONFIG={shlex.quote(str(config))}\n'
                f'if [[ -x {binary} ]] && ! {test}; then\n'
                f'    eval "$({binary} init {shell})"\nfi')
    if shell == 'bash':
        # The older RTD Bash profile may already have initialized Starship.
        # Restore its saved user hook instead of dropping unrelated commands.
        prefix = 'if [[ ${PROMPT_COMMAND-} == starship_precmd ]]; then PROMPT_COMMAND=${STARSHIP_PROMPT_COMMAND-}; fi\n'
        user = r'\[\e[1;32m\]\u@\h\[\e[0m\] ' if prompt == 'classic' else ''
        return prefix + "PS1='" + user + r"\[\e[1;34m\]\w\[\e[0m\] \$ '"
    user = '%F{green}%n@%m%f ' if prompt == 'classic' else ''
    return ('precmd_functions=(${precmd_functions:#prompt_starship_precmd})\n'
            'preexec_functions=(${preexec_functions:#prompt_starship_preexec})\n'
            f"PROMPT='{user}%F{{blue}}%~%f %# '\nRPROMPT=''")


def osc_code(colors):
    """Generate terminal palette escape sequences."""
    bg, fg, cursor, *ansi = colors
    escapes = [f'4;{i};{color}' for i, color in enumerate(ansi)] + ['10;' + fg, '11;' + bg, '12;' + cursor]
    return "if [[ -t 1 && ${TERM:-dumb} != dumb && ${TERM:-} != linux ]]; then\n    printf '" + ''.join(
        r'\033]' + value + r'\007' for value in escapes) + "'\nfi"


class TerminalSettings(Settings):
    """Snapshot only our delimited rc blocks, not the user's full shell history/config."""
    def __init__(self, studio):
        """Initialize the profile settings adapter."""
        super().__init__()
        self.studio = studio

    def setting(self, schema):
        """Resolve the settings object for a terminal target."""
        if ':' in schema and schema not in self.cache:
            kind, path = schema.split(':', 1)
            if not any(kind == profile and path.startswith(prefix) and
                       re.fullmatch(r'[0-9a-fA-F-]+/', path[len(prefix):])
                       for _, profile, prefix in PROFILES.values()):
                raise StudioError('Invalid terminal profile path.')
            definition = self.source.lookup(kind, True)
            if not definition:
                raise StudioError(f'Missing terminal profile schema: {kind}')
            self.cache[schema] = self.Gio.Settings.new_full(definition, None, path)
        return super().setting(schema)

    def block(self, shell, key):
        """Build a managed startup file block."""
        path = startup_file(self.studio, shell)
        self.studio.safe(path)
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise StudioError(f'Will not overwrite linked or non-regular {path}. Choose Keep current for the prompt.')
        if key not in ('prompt', 'colors'):
            raise StudioError('Unknown terminal setting.')
        data = path.read_bytes() if path.exists() else b''
        start = f'\n# >>> RTD Theme Studio: {key} >>>\n'.encode()
        end = f'# <<< RTD Theme Studio: {key} <<<\n'.encode()
        before, found, tail = data.partition(start)
        body, closed, after = tail.partition(end)
        if bool(found) != bool(closed) or start in tail or end in before or end in after:
            raise StudioError(f'Incomplete or duplicate RTD {key} section in {path}. Repair its markers and retry.')
        return path, before, start, body, end, after

    def get(self, schema, key):
        """Read a terminal setting."""
        if schema not in SHELLS:
            return super().get(schema, key)
        path, _, _, body, _, _ = self.block(schema, key)
        return body.decode() if body else ('' if path.exists() else None)

    def check(self, schema, key, value):
        """Validate the target before applying a change."""
        if schema not in SHELLS:
            return super().check(schema, key, value)
        self.block(schema, key)
        if value:
            run([schema, '-n'], input=value)

    def set(self, schema, key, value):
        """Write one terminal setting."""
        if schema not in SHELLS:
            return super().set(schema, key, value)
        try:
            path, before, start, _, end, after = self.block(schema, key)
            data = before + (start + value.encode() + end if value else b'') + after
            if not data and value is None:
                path.unlink(missing_ok=True)
                return
            path.parent.mkdir(parents=True, exist_ok=True)
            mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                tmp.write(data)
            try:
                os.chmod(tmp.name, mode)
                Path(tmp.name).replace(path)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
        except OSError as error:
            raise StudioError(f'Cannot update shell settings: {error}') from error


def engine(studio):
    """Resolve the Studio engine for the current account."""
    # Reuse Studio's lock, preflight, pending marker and rollback, but don't
    # consume a desktop Undo when changing only a terminal.
    session = Studio(home=studio.home, settings=TerminalSettings(studio))
    session.state = studio.state / 'terminal'
    return session


def undo(studio):
    """Restore prior profile and startup file contents."""
    session = engine(studio)
    session.recover(undo=not (session.state / 'pending.json').exists())
    return 'Terminal settings restored. Reopen the terminal to reload your shell.'


def oem_terminal(studio, action):
    """Use the RTD preset without letting a switch undo somebody else's edit."""
    session = engine(studio)
    owner = 'oem-terminal'
    enabled = session.owns_change(owner)
    if action == 'status':
        return 'on' if enabled else 'off'
    if action == 'off':
        if enabled:
            session.recover(undo=True, owner=owner)
        return 'off'
    if action != 'on':
        raise StudioError('Expected on, off or status.')
    if enabled:
        return 'on'
    target = targets()[0]
    font = None if target == 'portable' else 'droid-regular'
    return apply(studio, target, default_shell(), 'gnome-dark', 'titus-rounded', font, 10, owner=owner)


def apply(studio, target='auto', shell=None, palette=None, prompt='keep', font=None, size=12, colors=None,
          owner=None):
    """Apply palette and prompt changes as one reversible operation."""
    if os.geteuid() == 0:
        raise StudioError('Run Theme Studio as your normal account.')
    shell = shell or default_shell()
    if target == 'auto':
        target = targets()[0]
    if target not in TARGETS or shell not in SHELLS or prompt not in PROMPTS:
        raise StudioError('Unknown terminal, shell or prompt.')
    if palette is not None and palette not in PALETTES:
        raise StudioError('Unknown terminal palette.')
    if colors is None and palette:
        colors = PALETTES[palette]
    if colors is not None:
        validate(colors)
    if not colors and not font and prompt == 'keep':
        raise StudioError('Choose terminal colors, a prompt or a font.')
    if font and (target == 'portable' or not 6 <= size <= 48):
        raise StudioError('Choose a supported terminal and a font size from 6 to 48.')
    session = engine(studio)
    if target != 'portable' and (colors or font) and target not in targets():
        requirements.require(target)
        # GLib caches the schema source. See packages installed by this
        # operation without restarting Studio or discarding the selection.
        settings = session.settings
        settings.source = settings.Gio.SettingsSchemaSource.new_from_directory(
            '/usr/share/glib-2.0/schemas', settings.source, False)
    if (session.state / 'pending.json').exists():
        raise StudioError('Use Undo terminal change to recover the interrupted update, then retry.')
    changes = []
    if prompt != 'keep' or (target == 'portable' and colors):
        requirements.require(shell)
        session.settings.block(shell, 'prompt' if prompt != 'keep' else 'colors')
    if target == 'portable' and prompt in TITUS:
        # OSC cannot select a font. Offer the bundled face on fresh desktops
        # so the user can choose it in the emulator after applying the prompt.
        if not any('Nerd Font' in name for name in assets.installed_fonts()):
            assets.install_font(studio, 'droid-regular')
    if font:
        if font in assets.FAMILIES:
            assets.install_font(studio, font)
            font = assets.FAMILIES[font]
        elif font not in assets.installed_fonts(mono=True):
            raise StudioError('Choose an installed monospace family or a font from the catalog.')
    if target != 'portable' and (colors or font):
        changes.extend(profile_changes(session, target, colors, font, size))
        # A previous portable OSC block otherwise wins over native profiles
        # on every new shell, making the new palette appear ineffective.
        rc = startup_file(studio, shell)
        if colors and rc.is_file() and not rc.is_symlink() and session.settings.get(shell, 'colors'):
            changes.append((shell, 'colors', None))
    if target == 'portable' and colors:
        changes.append((shell, 'colors', osc_code(colors)))
    if prompt != 'keep' and (prompt != 'remove' or session.settings.get(shell, 'prompt')):
        changes.append((shell, 'prompt', prompt_code(studio, shell, prompt)))
    if not changes:
        return 'There is no Studio prompt to remove.'

    for index, (schema, key, value) in enumerate(changes):
        if schema in SHELLS and value:
            changes[index] = (schema, key, f'if [[ $- == *i* ]]; then\n{value}\nfi\n')

    session.transaction(changes, owner=owner)
    message = 'Terminal theme applied. Open a new terminal window to load the changes.'
    if prompt in TITUS and not font:
        message += ' Use a Nerd Font for the separators. For the matching look, select DroidSansM Nerd Font 10.'
    return message
