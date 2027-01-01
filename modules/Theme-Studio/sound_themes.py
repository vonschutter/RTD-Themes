#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  sound_themes.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Install and preview per-user GNOME event schemes, with reversible login sounds.
#:: Value:        Preview clips before changing login or event sounds.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Install and preview per-user GNOME event schemes, with reversible login sounds.

Use rtd-theme-studio apply-plus jazz, apply-sounds nature --login, or
preview-sound robotz --event window-new. Custom clips stay in the account.
Requires Python 3, Gio and a local player. Interactive repairs ask first;
login playback never installs packages. The shared installer calls extract()
in staging for themes/assets/sounds. No account is modified during system installation.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile

from presets import HERE, ROOT
from studio import StudioError, asset_cache, quote
import theme_requirements as requirements

SCHEMA = 'org.gnome.desktop.sound'
ARCHIVE = 'Plus!-Sound-Themes.zip'
ARCHIVE_SHA256 = '3852cd7a87a25e70e23f4539ade4659f594e803b3feaa331cd4e45131715ea3b'
FOLDERS = {
    'baseball': 'Baseball', 'dangerous-creatures': 'Dangerous Creatures',
    'inside-your-computer': 'Inside Your Computer', 'jungle': 'Jungle',
    'leonardo-da-vinci': 'Leonardo Da Vinci', 'musica': 'Musica', 'mystery': 'Mystery',
    'nature': 'Nature', 'robotz': 'Robotz', 'science': 'Science', 'space': 'Space',
    'sports': 'Sports', 'the-60s-usa': "The 60's USA", 'the-golden-era': 'The Golden Era',
    'travel': 'Travel', 'underwater': 'Underwater', 'utopia': 'Utopia', 'windows-98': 'Windows 98',
}
PACKS = {key: (name, {}) for key, name in FOLDERS.items()}
PACKS.update({
    'win95': ('Windows 95 Classic', {'desktop-login': 'The Microsoft Sound.ogg',
                                     'desktop-logout': 'Windows NT Logoff Sound.ogg'}),
    'win10': ('Windows 10', {'desktop-login': 'Windows Logon Sound.ogg',
                             'desktop-logout': 'Windows Logoff Sound.ogg'}),
    'classic': ('RTD Classic', {'desktop-login': 'Logon.ogg', 'desktop-logout': 'Logoff.ogg',
                                'complete': 'bundleinst.ogg'}),
    'hal': ('HAL', {'desktop-login': 'HAL-Operational.ogg', 'dialog-error': 'HAL-Sorry.ogg',
                    'dialog-warning': 'HAL-Sorry.ogg', 'complete': 'HAL-Operational.ogg'}),
    'xp': ('Windows XP', {'desktop-login': 'Windows XP Startup.ogg',
                          'desktop-logout': 'Windows XP Logoff Sound.ogg'}),
    'local': ('Custom folder', {}),
})

# Ordered choices cover both old naming conventions and incomplete packs.
# A missing action borrows a related clip from this scheme, never the last one.
EVENTS = {
    'desktop-login': ('startup', 'windows start'),
    'desktop-logout': ('exit windows', 'windows exit', 'close program', 'close', 'restore down', 'minimize'),
    'window-new': ('open program', 'open', 'restore up', 'menu popup'),
    'window-close': ('close program', 'close', 'restore down', 'minimize'),
    'window-minimized': ('minimize',),
    'window-maximized': ('maximize',),
    'window-unminimized': ('restore up', 'maximize'),
    'window-unmaximized': ('restore down', 'minimize'),
    'menu-popup': ('menu popup',),
    'menu-click': ('menu command',),
    'menu-popdown': ('close', 'menu command'),
    'menu-replace': ('open', 'menu popup'),
    'dialog-information': ('asterisk',),
    'dialog-question': ('question',),
    'dialog-warning': ('exclamation',),
    'dialog-error': ('critical stop',),
    'bell': ('beep', 'default', 'default sound'),
    'message': ('default sound', 'default'),
    'dialog-ok': ('menu command',),
    'dialog-cancel': ('close', 'menu command'),
    'dialog-critical': ('critical stop',),
    'dialog-program-error': ('program error', 'error'),
    'service-login': ('windows start', 'startup'),
    'service-logout': ('windows exit', 'exit windows', 'minimize'),
    'trash-empty': ('empty recycle bin', 'recycle'),
    'trash-emptying': ('recycle', 'empty recycle bin'),
    'device-added': ('open program', 'open', 'restore up', 'menu popup'),
    'device-removed': ('close program', 'close', 'restore down', 'minimize'),
    'device-added-failure': ('error', 'program error'),
    'complete': ('default', 'asterisk'),
}
# Freedesktop, GNOME Shell and libcanberra clients use different event IDs.
RELATED = {
    'bell': 'bell-terminal bell-window-system button-pressed link-pressed audio-volume-change',
    'message': 'message-new-instant message-new-email notification window-attention phone-outgoing-calling',
    'dialog-question': 'window-question',
    'dialog-warning': 'alarm-clock-elapsed battery-low battery-caution phone-incoming-call phone-outgoing-busy',
    'dialog-program-error': 'suspend-error drag-fail drag-failed network-connectivity-lost',
    'menu-click': 'button-released button-toggle-on button-toggle-off item-selected link-released '
                  'selection-changed notebook-tab-changed drag-drop drag-accept camera-shutter screen-capture',
    'menu-popup': 'tooltip-popup expander-toggle-on drag-start drag-begin',
    'menu-popdown': 'tooltip-popdown expander-toggle-off',
    'device-added': 'power-plug network-connectivity-established',
    'device-removed': 'power-unplug',
}
LOCAL_NAMES = {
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
ALIASES = {event: LOCAL_NAMES.get(event, ()) for event in
           [*EVENTS, *(event for group in RELATED.values() for event in group.split())]}


def extract(source, destination):
    """Expand only the verified sound collection into a new staging directory."""
    archive = source / 'payload/sound' / ARCHIVE
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size > 16 * 1024**2:
        raise StudioError(f'Missing or invalid {ARCHIVE}. Repair RTD Themes.')
    with archive.open('rb') as stream:
        if hashlib.sha256(stream.read()).hexdigest() != ARCHIVE_SHA256:
            raise StudioError(f'Checksum mismatch for {ARCHIVE}. Repair RTD Themes.')
        stream.seek(0)
        with zipfile.ZipFile(stream) as bundle:
            entries = bundle.infolist()
            if len(entries) != 296 or sum(item.file_size for item in entries) > 32 * 1024**2:
                raise StudioError('Unexpected sound collection size.')
            destination.mkdir()

            for item in entries:
                directory, _, filename = item.filename.partition('/')
                if (directory not in FOLDERS.values() or '/' in filename or '\\' in filename
                        or not filename.endswith('.ogg') or not stat.S_ISREG(item.external_attr >> 16)):
                    raise StudioError('Invalid sound archive member.')
                target = destination / directory / filename
                target.parent.mkdir(exist_ok=True)
                with target.open('xb') as output:
                    output.write(bundle.read(item))
                target.chmod(0o644)

    for folder in FOLDERS.values():
        scheme_clips(destination / folder)

    return len(entries)


def collection():
    """Resolve the selected event sound collection."""
    # Both installation modes publish the same themes/assets tree. Running a
    # source checkout directly needs no privileged extraction or second download.
    installed = ROOT / 'assets/sounds'
    if ROOT.name == 'themes' and installed.is_dir():
        return installed
    cache = asset_cache('sound') / ARCHIVE_SHA256
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache.parent) as stage:
            tree = Path(stage) / 'sounds'
            extract(ROOT, tree)
            try:
                tree.rename(cache)
            except OSError:
                if not cache.is_dir():
                    raise
    return cache


def scheme_clips(folder):
    """Normalize capitalization, including historical 'Windows Start' names."""
    if folder.is_symlink() or not folder.is_dir():
        raise StudioError(f'Missing sound theme: {folder.name}. Repair RTD Themes.')
    prefix = folder.name.casefold() + ' '
    files = {path.stem.casefold()[len(prefix):]: path for path in folder.glob('*.ogg')
             if path.stem.casefold().startswith(prefix) and not path.is_symlink() and path.is_file()}
    result = {}

    for event, choices in EVENTS.items():
        match = next((files[key] for key in choices if key in files), None)
        if not match:
            raise StudioError(f'Missing {event} in {folder.name}. Repair RTD Themes.')
        result[event] = match

    for parent, aliases in RELATED.items():

        for event in aliases.split():
            result[event] = result[parent]

    return result


def clips(pack, directory=None):
    """List available clips in the collection."""
    if pack not in PACKS:
        raise StudioError('Unknown sound theme.')
    if pack != 'local':
        base = 'windows-98' if pack in ('win95', 'win10') else pack
        events = scheme_clips(collection() / FOLDERS[base]) if base in FOLDERS else {}
        from theme_archives import media_directory
        sounds = media_directory('sound/Events.zip')
        events.update({key: sounds / filename for key, filename in PACKS[pack][1].items()})
        if pack in ('win95', 'win10'):
            events['service-login'] = events['desktop-login']
            events['service-logout'] = events['desktop-logout']
        return events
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
    """Read the selected audio clip."""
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


def players(*, repair=True):
    """Reuse desktop players in order; never prompt or install at login."""
    names = ('pw-play', 'paplay', 'canberra-gtk-play')
    available = [tool for name in names if (tool := requirements.system_tool(name))]
    if available:
        return available
    if repair:
        requirements.require('canberra-gtk-play')
        return players(repair=False)
    raise StudioError('No sound player available. Reapply the sound theme to repair playback.')


def play(path, *, repair=True):
    """Play a local sound with the available backend."""
    read_clip(path)

    for command in players(repair=repair):
        options = ['--file'] if Path(command).name == 'canberra-gtk-play' else []
        try:
            result = subprocess.run([command, *options, str(path.absolute())], timeout=60, check=False,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except subprocess.TimeoutExpired as error:
            raise StudioError('Playback timed out. Check your audio output.') from error
        except OSError:
            continue
        if result.returncode == 0:
            return

    raise StudioError('Playback failed. Check the audio output and retry.')


def preview_file(path):
    """Locate a playable file for the preview."""
    play(path)
    return f'Played {path.name}'


def preview(pack, event='desktop-login', directory=None, overrides=None):
    """Audition the selected sound without applying the scheme."""
    audio = selected(pack, directory, overrides)
    if event not in audio:
        raise StudioError(f'No {event} sound in this theme. Available: {", ".join(audio)}')
    play(audio[event])
    return f'Played {event} · {audio[event].name}'


def prepare(studio, pack, directory=None, overrides=None):
    """Build a complete, isolated event map. Never overlay the previous scheme."""
    if os.geteuid() == 0:
        raise StudioError('Apply sounds as your desktop user.')
    sounds = studio.safe(studio.data / 'sounds')
    sounds.mkdir(parents=True, exist_ok=True)
    events = selected(pack, directory, overrides)
    index = (f'[Sound Theme]\nName={PACKS[pack][0]}\nInherits=freedesktop\nDirectories=stereo\n'
             '\n[stereo]\nOutputProfile=stereo\n')
    digest = hashlib.sha256(index.encode())
    with tempfile.TemporaryDirectory(dir=sounds) as work:
        candidate = Path(work) / 'pack'
        stereo = candidate / 'stereo'
        stereo.mkdir(parents=True)
        (candidate / 'index.theme').write_text(index)
        samples = {}

        for event, path in sorted(events.items()):
            # Share a clip between aliases without embedding a link to the
            # installation or to the user's removable source directory.
            if path not in samples:
                suffix, data = read_clip(path)
                output = stereo / f'{event}.{suffix}'
                output.write_bytes(data)
                samples[path] = output, hashlib.sha256(data).digest()
            else:
                first, _ = samples[path]
                output = stereo / (event + first.suffix)
                try:
                    os.link(first, output)
                except OSError:
                    shutil.copyfile(first, output)
            digest.update(event.encode() + samples[path][1])

        name = f'RTD-{pack}-{digest.hexdigest()[:16]}'
        target = studio.safe(sounds / name)
        if target.is_symlink():
            raise StudioError('Refusing to replace a linked sound theme.')
        if target.exists():
            expected = {p.relative_to(candidate) for p in candidate.rglob('*')}
            if {p.relative_to(target) for p in target.rglob('*')} != expected:
                raise StudioError(f'Unexpected sound files in {target}. Move it aside and retry.')

            for relative in expected:
                sample, installed = candidate / relative, target / relative
                if installed.is_symlink() or (sample.is_file() and
                        (not installed.is_file() or installed.stat().st_size != sample.stat().st_size
                         or installed.read_bytes() != sample.read_bytes())):
                    raise StudioError(f'Modified sound theme at {target}. Move it aside and retry.')

        else:
            candidate.rename(target)
    return name, events


def active(studio):
    """Return a known Studio scheme and its exact active directory, or None."""
    if not studio.settings.has(SCHEMA, 'theme-name'):
        return None
    name = studio.settings.get(SCHEMA, 'theme-name').strip("'")
    match = re.fullmatch(r'RTD-([a-z0-9-]+)-[0-9a-f]{16}', name)
    if match and match[1] in PACKS:
        return match[1], studio.safe(studio.data / 'sounds' / name / 'stereo')
    return None


def applied_overrides(stereo, originals):
    """Read per-event customizations back from the active, immutable scheme."""
    changed = {}

    for path in stereo.glob('*'):
        if path.stem not in ALIASES or path.suffix not in ('.oga', '.wav') or path.is_symlink():
            continue
        original = originals.get(path.stem)
        if not original or not original.is_file() or read_clip(path) != read_clip(original):
            changed[path.stem] = path

    return changed


def play_login(studio):
    """Resolve the current clip at sign-in, not the clip from a previous desktop."""
    current = active(studio)
    if not current or studio.settings.get(SCHEMA, 'event-sounds') != 'true':
        return

    for suffix in ('oga', 'wav'):
        path = current[1] / ('desktop-login.' + suffix)
        if path.is_file():
            play(path, repair=False)
            return


OLD_LOGIN = '''[Desktop Entry]
Type=Application
Name=RTD login sound
OnlyShowIn=GNOME;
Exec=canberra-gtk-play --id=desktop-login
NoDisplay=true
Terminal=false
X-RTD-Managed=true
'''


def login_text(folder=None):
    """Render the login sound launcher."""
    # Use Studio's own code directly: a missing runtime must not launch its
    # package installer while the desktop is starting.
    from studio import desktop_argument
    script = desktop_argument((folder or HERE) / 'studio.py')
    return OLD_LOGIN.replace('canberra-gtk-play --id=desktop-login',
                             f'/usr/bin/python3 -E -s -B {script} play-login')


def login_entry(studio):
    """Resolve the current login sound entry."""
    path = studio.safe(studio.config / 'autostart/rtd-studio-sound.desktop')
    known = [OLD_LOGIN, login_text()]
    if ROOT.name == 'themes':
        known.append(login_text(ROOT.parent / 'modules/Theme-Studio'))
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.read_text() not in known)):
        raise StudioError('Preserving your modified RTD login entry. Check it before retrying.')
    return path


def previous_entry(studio):
    """Read the entry saved before activation."""
    return studio.safe(studio.config / 'autostart/rtd-startup-sound.desktop')


def login_state(studio):
    """Report the effective login sound state."""
    entry = login_entry(studio)
    return {'enabled': entry.is_file(), 'old_format': entry.is_file() and entry.read_text() == OLD_LOGIN,
            'oem': previous_entry(studio).is_file()}


def set_login(studio, enabled):
    """Suspend only a recognized OEM sound, preserving it for Undo."""
    restoring = isinstance(enabled, dict)
    state = enabled if restoring else {'enabled': enabled}
    path = login_entry(studio)
    oem = previous_entry(studio)
    backup = oem.with_suffix('.desktop.rtd-suspended')
    if state['enabled'] and not restoring and (oem.exists() or oem.is_symlink()):
        helper = str(studio.data / 'rtd/startup-sound/play-startup-sound.sh')
        lines = oem.read_text().splitlines() if oem.is_file() and not oem.is_symlink() else []
        if ('Name=RTD Startup Sound' not in lines or 'Exec=' + helper.replace(' ', '\\ ') not in lines
                or backup.exists() or backup.is_symlink()):
            raise StudioError('Disable the existing custom startup sound in OEM Tweaks before enabling login audio.')
        oem.rename(backup)
    if state['enabled']:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = OLD_LOGIN if state.get('old_format') else login_text()
        if not path.exists() or path.read_text() != text:
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                candidate = Path(tmp) / path.name
                candidate.write_text(text)
                candidate.replace(path)
    else:
        path.unlink(missing_ok=True)
    if state.get('oem') and not oem.exists() and not oem.is_symlink() and backup.is_file() and not backup.is_symlink():
        backup.rename(oem)


def changes(studio, pack, directory, login, overrides=None):
    """Collect the file changes for this sound scheme."""
    name, events = prepare(studio, pack, directory, overrides)
    if login:
        if 'desktop-login' not in events:
            raise StudioError('Choose a desktop-login clip or turn off login playback.')
        players()
    # The single theme-name switch drops every old event association at once.
    # Fresh themes inherit only freedesktop, not any previous RTD scheme.
    return [(SCHEMA, 'theme-name', quote(name)), (SCHEMA, 'event-sounds', 'true'),
            (SCHEMA, 'input-feedback-sounds', 'true')]


def default_changes(studio):
    """Reset only the sound settings Studio owns when leaving a sound-enabled look."""
    if not active(studio):
        return []
    return [(SCHEMA, key, studio.settings.default(SCHEMA, key))
            for key in ('theme-name', 'event-sounds', 'input-feedback-sounds')]


def reset(studio):
    """Restore the prior event and login sounds."""
    changeset = default_changes(studio)
    if not changeset and not login_entry(studio).exists():
        return 'No Studio sound associations to clear.'
    return studio.transaction(changeset, login=False, success='Restored system sounds and removed Studio login playback.')
