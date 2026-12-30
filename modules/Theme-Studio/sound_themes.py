"""Install reversible GNOME event and login sounds for the current account.

Run rtd-theme-studio apply-sounds classic --login, or apply-sounds local
--directory ~/bin/LegacyCustomSounds. Preview with preview-sound classic.
No root is needed. GNOME, Gio and local Ogg Vorbis or WAV clips are used.
Playback reuses a host player; the Studio dependency dialog can install one.
Unattended operation follows Studio's package policy. Undo restores GNOME
settings and the managed login entry, leaving reusable audio files in place.
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from presets import ROOT
from studio import StudioError, quote
import theme_requirements as requirements

SCHEMA = 'org.gnome.desktop.sound'
PACKS = {
    'classic': ('RTD Classic', {'desktop-login': 'Logon.ogg', 'desktop-logout': 'Logoff.ogg',
                                'complete': 'bundleinst.ogg'}),
    'hal': ('HAL', {'desktop-login': 'HAL-Operational.ogg', 'dialog-error': 'HAL-Sorry.ogg',
                    'dialog-warning': 'HAL-Sorry.ogg', 'complete': 'HAL-Operational.ogg'}),
    'xp': ('Windows XP', {'desktop-login': 'Windows XP Startup.ogg',
                          'desktop-logout': 'Windows XP Logoff Sound.ogg'}),
    'local': ('Custom folder', {}),
}
# Standard event filenames take priority over historical Windows clip names.
ALIASES = {
    'desktop-login': ('Windows XP Startup', 'Windows XP Logon Sound', 'Logon', 'start'),
    'desktop-logout': ('Windows XP Shutdown', 'Windows XP Logoff Sound', 'Logoff'),
    'dialog-error': ('Windows XP Error', 'DS9 ERROR', 'UH-OH-'),
    'dialog-warning': ('Windows XP Exclamation', 'UHOH'),
    'dialog-information': ('Windows XP Ding', 'ding'),
    'bell-terminal': ('ding', 'Windows XP Ding'),
    'message-new-instant': ('Windows XP Notify', 'notify'),
    'device-added': ('Windows XP Hardware Insert', 'INSERT'),
    'device-removed': ('Windows XP Hardware Remove',),
    'device-added-failure': ('Windows XP Hardware Fail',),
    'trash-empty': ('Windows XP Recycle', 'recycle'),
    'battery-low': ('Windows XP Battery Low',),
    'complete': ('chimes', 'AFFIRMATIVE'),
    'window-minimized': ('Windows XP Minimize',),
    'window-maximized': ('Windows XP Maximize',),
    'phone-incoming-call': ('ringin',),
}
LOGIN = '''[Desktop Entry]
Type=Application
Name=RTD login sound
OnlyShowIn=GNOME;
Exec=canberra-gtk-play --id=desktop-login
NoDisplay=true
Terminal=false
X-RTD-Managed=true
'''


def clips(pack, directory=None):
    if pack not in PACKS:
        raise StudioError('Unknown sound theme.')
    if pack != 'local':
        return {key: ROOT / 'sound' / filename for key, filename in PACKS[pack][1].items()}
    folder = Path(directory).expanduser() if directory else Path.home() / 'bin/LegacyCustomSounds'
    if not folder.is_dir():
        raise StudioError('Choose a local sound folder with named WAV, OGA or OGG clips.')
    files = {path.stem.casefold(): path for path in sorted(folder.iterdir())
             if path.suffix.lower() in ('.oga', '.ogg', '.wav') and not path.is_symlink() and path.is_file()}
    result = {}
    for key, aliases in ALIASES.items():
        for name in (key, *aliases):
            if name.casefold() in files:
                result[key] = files[name.casefold()]
                break
    if not result:
        raise StudioError('No recognized event sounds. Try desktop-login.ogg or dialog-error.wav.')
    return result


def read_clip(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16 * 1024**2:
        raise StudioError(f'Expected a regular audio file under 16 MiB: {path.name}')
    data = path.read_bytes()
    if data.startswith(b'OggS') and b'vorbis' in data[:128]:
        return 'oga', data
    if data.startswith(b'RIFF') and data[8:12] == b'WAVE':
        return 'wav', data
    raise StudioError(f'Unsupported audio in {path.name}. Use WAV or Ogg Vorbis.')


def selected(pack, directory=None, overrides=None):
    """Apply only explicit event choices, never infer paths from a clip name."""
    audio = clips(pack, directory)
    for event, path in (overrides or {}).items():
        if event not in ALIASES:
            raise StudioError(f'Unsupported sound event: {event}')
        audio[event] = Path(path).expanduser()
    return audio


def preview(pack, event='desktop-login', directory=None, overrides=None):
    audio = selected(pack, directory, overrides)
    if event not in audio:
        raise StudioError(f'No {event} sound in this theme. Available: {", ".join(audio)}')
    path = audio[event].absolute()
    read_clip(path)
    for name in ('pw-play', 'paplay', 'canberra-gtk-play'):
        if requirements.system_tool(name):
            break
    else:
        requirements.require('canberra-gtk-play')
    command = [name, '--file', str(path)] if name == 'canberra-gtk-play' else [name, str(path)]
    if subprocess.run(command, timeout=60, check=False).returncode:
        raise StudioError('Playback failed. Check the audio output and retry.')
    return f'Played {event} · {path.name}'


def prepare(studio, pack, directory=None, overrides=None):
    """Publish immutable, content-addressed samples; never execute imported files."""
    if os.geteuid() == 0:
        raise StudioError('Apply sounds as your desktop user.')
    sounds = studio.safe(studio.data / 'sounds')
    sounds.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(pack.encode())
    events = selected(pack, directory, overrides)
    with tempfile.TemporaryDirectory(dir=sounds) as work:
        candidate = Path(work) / 'pack'
        stereo = candidate / 'stereo'
        stereo.mkdir(parents=True)
        for event, path in events.items():
            suffix, data = read_clip(path)
            digest.update(event.encode() + hashlib.sha256(data).digest())
            (stereo / f'{event}.{suffix}').write_bytes(data)
        name = f'RTD-{pack}-{digest.hexdigest()[:16]}'
        target = studio.safe(sounds / name)
        (candidate / 'index.theme').write_text(
            f'[Sound Theme]\\nName={PACKS[pack][0]}\\nInherits=freedesktop\\nDirectories=stereo\\n'
            '\\n[stereo]\\nOutputProfile=stereo\\n')
        if target.is_symlink():
            raise StudioError('Refusing to replace a linked sound theme.')
        if target.exists():
            for sample in candidate.rglob('*'):
                installed = target / sample.relative_to(candidate)
                if installed.is_symlink() or (sample.is_file() and
                        (not installed.is_file() or installed.read_bytes() != sample.read_bytes())):
                    raise StudioError(f'Modified sound theme at {target}. Move it aside and retry.')
        else:
            candidate.rename(target)
    return name, events


def login_entry(studio):
    path = studio.safe(studio.config / 'autostart/rtd-studio-sound.desktop')
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.read_text() != LOGIN)):
        raise StudioError('Preserving your modified RTD login entry. Check it before retrying.')
    return path


def set_login(studio, enabled):
    path = login_entry(studio)
    if not enabled:
        path.unlink(missing_ok=True)
    elif not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x') as out:
            out.write(LOGIN)


def changes(studio, pack, directory, login, overrides=None):
    name, events = prepare(studio, pack, directory, overrides)
    if login:
        if 'desktop-login' not in events:
            raise StudioError('Choose a desktop-login clip or turn off login playback.')
        if (studio.config / 'autostart/rtd-startup-sound.desktop').is_file():
            raise StudioError('Disable Startup Sound in OEM Tweaks first to avoid playing two login sounds.')
        requirements.require('canberra-gtk-play')
    return [(SCHEMA, 'theme-name', quote(name)), (SCHEMA, 'event-sounds', 'true')]
