"""Install compatible GNOME Shell dependencies, separately from activating them."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request
import zipfile

SHELL = 'org.gnome.shell'
USER_THEMES = 'user-theme@gnome-shell-extensions.gcampax.github.com'
PANEL = 'dash-to-panel@jderose9.github.com'
DOCK = 'dash-to-dock@micxgx.gmail.com'
UBUNTU_DOCK = 'ubuntu-dock@ubuntu.com'
LAYOUTS = {'panel': PANEL, 'dock': DOCK}
CAFFEINE = 'caffeine@patapon.info'
APPS_MENU = 'apps-menu@gnome-shell-extensions.gcampax.github.com'
INDICATORS = 'appindicatorsupport@rgcjonas.gmail.com'
UBUNTU_INDICATORS = 'ubuntu-appindicators@ubuntu.com'
COVERFLOW = 'CoverflowAltTab@palatis.blogspot.com'
DESKTOP_ICONS = 'ding@rastersoft.com'
# Only these extensions can be requested, never an arbitrary URL from a saved look.
IDS = {USER_THEMES: 19, DOCK: 307, PANEL: 1160, CAFFEINE: 517, APPS_MENU: 6,
       INDICATORS: 615, COVERFLOW: 97, DESKTOP_ICONS: 2087}
SITE = 'https://extensions.gnome.org'


def roots(data):
    return [base / 'gnome-shell/extensions' for base in
            (data, Path('/usr/local/share'), Path('/usr/share'))]


def shell_version():
    result = command('gnome-shell', '--version')
    match = re.search(r'(\d+)(?:\.(\d+))?', result)
    if not match:
        raise ValueError(f'Cannot determine GNOME Shell version: {result}')
    return match[1] if int(match[1]) >= 40 else match[0]


def command(*args, **kwargs):
    try:
        result = subprocess.run(args, text=True, capture_output=True, timeout=60, **kwargs)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f'Cannot run {args[0]}: {error}') from error
    if result.returncode:
        raise ValueError(f'{" ".join(args)} failed: {result.stderr.strip()}')
    return result.stdout


def compatible(metadata, uuid, version):
    return (isinstance(metadata, dict) and metadata.get('uuid') == uuid
            and isinstance(metadata.get('shell-version'), list) and version in metadata['shell-version'])


def installed(data, uuid, version):
    for index, root in enumerate(roots(data)):
        path = root / uuid
        if not path.exists():
            continue
        try:
            metadata = json.loads((path / 'metadata.json').read_text())
        except (ValueError, OSError):
            return None
        if not compatible(metadata, uuid, version) or not (path / 'extension.js').is_file():
            return None
        schemas = path / 'schemas'
        if schemas.is_dir() and not (schemas / 'gschemas.compiled').is_file():
            if index or path.is_symlink() or schemas.is_symlink():
                return None
            if any(schemas.glob('*.gschema.xml')):
                command('glib-compile-schemas', str(schemas))
            else:
                schemas.rmdir()  # An empty directory hides distro-wide schemas.
        return path


def fetch(url, limit):
    with urllib.request.urlopen(url, timeout=35) as response:
        payload = response.read(limit + 1)
        if not response.url.startswith('https://') or len(payload) > limit:
            raise ValueError('Unsafe or oversized extension download.')
        return payload


def install(data, uuid, version):
    """Use GNOME's bundle installer in staging; never unpack over a local copy."""
    root = roots(data)[0]
    target = root / uuid
    if uuid not in IDS or target.is_symlink():
        raise ValueError(f'Cannot automatically replace {target}.')
    if target.exists():
        metadata = json.loads((target / 'metadata.json').read_text())
        if metadata.get('uuid') != uuid:
            raise ValueError(f'Unexpected local extension at {target}.')
    info = json.loads(fetch(f'{SITE}/extension-info/?pk={IDS[uuid]}', 2**20))
    tag = info.get('shell_version_map', {}).get(version, {}).get('pk')
    if info.get('uuid') != uuid or not isinstance(tag, int):
        raise ValueError(f'No compatible release for GNOME Shell {version}.')
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=data) as tmp:
        stage = Path(tmp)
        bundle = stage / 'extension.zip'
        bundle.write_bytes(fetch(f'{SITE}/download-extension/{uuid}.shell-extension.zip?version_tag={tag}', 32 * 2**20))
        with zipfile.ZipFile(bundle) as archive:
            if (sum(entry.file_size for entry in archive.infolist()) > 128 * 2**20
                    or 'metadata.json' not in archive.namelist()
                    or not compatible(json.loads(archive.read('metadata.json')), uuid, version)):
                raise ValueError('Unexpected extension bundle metadata or size.')
        command('gnome-extensions', 'install', str(bundle),
                env={**os.environ, 'XDG_DATA_HOME': tmp, 'XDG_CACHE_HOME': tmp, 'TMPDIR': tmp, 'GIO_USE_VFS': 'local'})
        path = installed(stage, uuid, version)
        if not path or not path.is_relative_to(stage):
            raise ValueError('GNOME did not install the requested extension.')
        if target.exists():
            # A stale user copy shadows even a compatible system package. Keep it
            # outside Shell's search path, and restore it if promotion fails.
            backup = Path(tempfile.mkdtemp(prefix='rtd-extension-backup-', dir=data)) / uuid
            target.rename(backup)
            try:
                path.rename(target)
            except OSError:
                backup.rename(target)
                raise
        else:
            path.rename(target)
    return target


def ensure(data, requested):
    if os.geteuid() == 0:
        raise ValueError('Install GNOME extensions as your desktop user.')
    version = shell_version()
    paths = {}
    for uuid in requested:
        try:
            paths[uuid] = installed(data, uuid, version) or install(data, uuid, version)
        except (ValueError, OSError, zipfile.BadZipFile) as error:
            raise ValueError(f'Cannot install {uuid} for GNOME {version}: {error}') from error
    return paths


def activation(settings, requested, previous=None):
    """Return ordinary appearance changes, so undo also restores the layout."""
    from gi.repository import GLib

    def current(key):
        return GLib.Variant.parse(None, settings.get(SHELL, key), None, None).unpack()

    conflict = set()
    if PANEL in requested or DOCK in requested:
        conflict = {PANEL, DOCK, UBUNTU_DOCK} - set(requested)
    changes = []
    if settings.has(SHELL, 'disable-user-extensions') and current('disable-user-extensions'):
        changes.append((SHELL, 'disable-user-extensions', 'false'))
    enabled = current('enabled-extensions') if previous is None else previous
    enabled = [item for item in enabled if item not in conflict]
    if settings.has(SHELL, 'disabled-extensions'):
        disabled = [item for item in current('disabled-extensions') if item not in requested]
        # Ubuntu Dock can be enabled by the session mode, not the user list.
        if conflict:
            disabled.append(UBUNTU_DOCK)
        changes.append((SHELL, 'disabled-extensions', GLib.Variant('as', list(dict.fromkeys(disabled))).print_(True)))
    enabled = list(dict.fromkeys([*enabled, *requested]))
    changes.append((SHELL, 'enabled-extensions', GLib.Variant('as', enabled).print_(True)))
    return changes


def status(requested):
    try:
        active = command('gnome-extensions', 'list', '--active').splitlines()
    except ValueError:
        active = []
    pending = [uuid for uuid in requested if uuid not in active]
    if pending:
        return (' Installed and enabled but not yet active: ' + ', '.join(pending)
                + '. Log out and back in once. If still inactive, check GNOME Extensions for errors.')
    return ''


def profile_dependencies(data, profile):
    """Match the legacy desktop profiles, using maintained tray/desktop extensions."""
    mac = profile in ('mac-bright', 'mac-dusk')
    if not mac and profile not in ('win10-light', 'win10-dark', 'crisp-day', 'crisp-evening', 'moca-smooth'):
        raise ValueError(f'Unknown profile: {profile}')
    layout = DOCK if mac or profile == 'moca-smooth' else PANEL
    indicators = UBUNTU_INDICATORS if installed(data, UBUNTU_INDICATORS, shell_version()) else INDICATORS
    return [USER_THEMES, layout, CAFFEINE, indicators, *([COVERFLOW, DESKTOP_ICONS] if mac else [APPS_MENU])]
