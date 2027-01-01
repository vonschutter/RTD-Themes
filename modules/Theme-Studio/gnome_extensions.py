#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  gnome_extensions.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Resolve GNOME extensions for Theme Studio, then verify live activation.
#:: Value:        Distinguish staged extensions from active Shell features.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio shell-status
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Resolve GNOME extensions for Theme Studio, then verify live activation.

Use rtd-theme-studio shell-status or rtd-theme-studio apply --shell Orchis-Dark.
Python 3, PyGObject and GNOME tools run as the user; interactive installation
asks permission. RTD_NONINTERACTIVE=1 uses verified staging without opening
Shell's confirmation dialog. A new login may be needed after staging.
OS looks set visible dock/panel preferences through the same Undo journal.
User Themes discovery is shared by the picker and diagnostics. Shell previews
and taskbar contrast use GDK 4 to parse literal colors, without loading CSS.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile

import theme_requirements as requirements

SHELL = 'org.gnome.shell'
USER_THEMES = 'user-theme@gnome-shell-extensions.gcampax.github.com'
THEME_CONTROLLERS = {
    'accent-user-theme@brgvos': 'Accent user theme',
    'signalshell@github.com.howbea': 'User Style',
}
RECOVERY = 'shell-recovery@rtd-themes'
APPS_MENU = 'apps-menu@gnome-shell-extensions.gcampax.github.com'
PANEL = 'dash-to-panel@jderose9.github.com'
DOCK = 'dash-to-dock@micxgx.gmail.com'
UBUNTU_DOCK = 'ubuntu-dock@ubuntu.com'
LAYOUTS = {'panel': PANEL, 'dock': DOCK}
IDS = {APPS_MENU: 6, USER_THEMES: 19, DOCK: 307, PANEL: 1160}
SCHEMAS = {
    APPS_MENU: ('org.gnome.shell.extensions.apps-menu', 'apps-menu-toggle-menu'),
    USER_THEMES: ('org.gnome.shell.extensions.user-theme', 'name'),
    DOCK: ('org.gnome.shell.extensions.dash-to-dock', 'dock-position'),
    PANEL: ('org.gnome.shell.extensions.dash-to-panel', 'panel-position'),
}
SITE = 'https://extensions.gnome.org'


def roots(data):
    """Enumerate the extension search directories."""
    return [base / 'gnome-shell/extensions' for base in
            (data, Path('/usr/local/share'), Path('/usr/share'))]


def shell_directories(home, data):
    """User Themes precedence: conventional theme folders, then system mode CSS."""
    system = [Path(p) for p in (os.getenv('XDG_DATA_DIRS') or '/usr/local/share:/usr/share').split(':')
              if Path(p).is_absolute()]
    folders = [home / '.themes', data / 'themes', *(p / 'themes' for p in system)]
    return folders, [p / 'gnome-shell/theme' for p in system]


def shell_stylesheets(home, data, name):
    """Follow User Themes' search order, including lower-priority copies."""
    if not name or '/' in name or name in ('.', '..'):
        return []
    directories, modes = shell_directories(home, data)
    candidates = [p / name / 'gnome-shell/gnome-shell.css' for p in directories]
    candidates.extend(p / (name + '.css') for p in modes)
    return [p for p in dict.fromkeys(candidates) if p.is_file()]


def shell_inventory(home, data):
    """Preview exactly the file the extension will load, including Shell-only themes."""
    directories, modes = shell_directories(home, data)
    found = {}

    for folder in directories:

        for path in folder.glob('*/gnome-shell/gnome-shell.css'):
            if path.is_file():
                found.setdefault(path.parent.parent.name, str(path.parent.parent))

    for folder in modes:

        for path in folder.glob('*.css'):
            if path.is_file():
                found.setdefault(path.stem, str(path))

    return found


def shell_colors(name, directory='', accent='#3584e4'):
    """Sample simple literal rules only. Never load a third-party stylesheet into GTK."""
    from gtk4_styles import palette_ink
    import gi
    gi.require_version('Gdk', '4.0')
    from gi.repository import Gdk
    css = ''
    if directory:
        path = Path(directory)
        if path.is_dir():
            path /= 'gnome-shell/gnome-shell.css'
        try:
            with path.open(errors='replace') as stream:
                css = stream.read(512 * 1024)
        except OSError:
            pass
    selectors = ('#panel', '#panel .panel-button', '.popup-menu-content', '.popup-menu .popup-menu-content',
                 '.quick-settings', '.quick-toggle:checked', '.quick-menu-toggle .quick-toggle:checked')
    rules = {key: {} for key in selectors}

    for block in re.sub(r'/\*.*?\*/', '', css, flags=re.S).split('}'):
        group, _, body = block.partition('{')

        for selector in group.split(','):
            rule = rules.get(selector.strip())
            if rule is not None:

                for prop in body.split(';'):
                    key, _, value = prop.partition(':')
                    rule[key.strip()] = value.split('!')[0].strip()

    def color(value, fallback):
        """Convert the supplied color to a preview value."""
        # Flatten translucent backgrounds onto a representative midtone desktop.
        rgba = Gdk.RGBA()
        if not value or not rgba.parse(value):
            return fallback
        return '#' + ''.join(f'{round(c * 255 * rgba.alpha + 103 * (1 - rgba.alpha)):02x}'
                             for c in (rgba.red, rgba.green, rgba.blue))

    def pixels(rule, key, fallback):
        """Extract pixel data for the preview."""
        value = re.match(r'([0-9]{1,4})(?:px|em|$)', rule.get(key, ''))
        return int(value[1]) if value else fallback

    def surface(rule, default):
        """Build the image surface used by the preview."""
        return color(rule.get('background-color', rule.get('background')), default)

    panel = rules['#panel']
    menu = {**rules['.popup-menu-content'], **rules['.popup-menu .popup-menu-content'], **rules['.quick-settings']}
    toggle = {**rules['.quick-toggle:checked'], **rules['.quick-menu-toggle .quick-toggle:checked']}
    light = 'light' in name.lower()
    bar = surface(panel, '#1c1c20')
    paper = surface(menu, '#fafafa' if light else '#38383c')
    accent = surface(toggle, accent)
    return dict(bar=bar, bar_ink=color(rules['#panel .panel-button'].get('color', panel.get('color')), palette_ink(bar)),
                paper=paper, ink=color(menu.get('color'), palette_ink(paper)), accent=accent,
                active=color(toggle.get('color'), palette_ink(accent)),
                inset=9 if pixels(panel, 'margin', 0) else 0,
                radius=min(18, pixels(panel, 'border-radius', 0)),
                corners=min(24, pixels(menu, 'border-radius', 20)))


def shell_status(studio, *, include_log=False):
    """Report configuration and Shell's extension state without enabling anything."""
    from studio import SHELL as schema
    settings = studio.settings
    name = settings.setting(schema).get_string('name') if settings.has(schema, 'name') else None
    styles = shell_stylesheets(studio.home, studio.data, name)
    session = live_shell(studio.data)
    info = session.call('GetExtensionInfo', USER_THEMES) if session else {}
    recovery = session.call('GetExtensionInfo', RECOVERY) if session else {}
    copies = [str(root / USER_THEMES) for root in roots(studio.data)
              if (root / USER_THEMES / 'extension.js').is_file()]
    report = {
        'selected': name,
        'expected_stylesheet': str(styles[0]) if styles else None,
        'shadowed_stylesheets': [str(p) for p in styles[1:]],
        'user_themes_copies': copies,
        'loaded_extension': info.get('path'),
        'active': info.get('state') == 1 if session else None,
        'extension_error': info.get('error') or None,
        'conflicting_extensions': {uuid: THEME_CONTROLLERS[uuid] for uuid in theme_conflicts(settings)},
        'unlock_recovery_active': recovery.get('state') == 1 if session else None,
    }
    if include_log and session and shutil.which('journalctl'):
        try:
            log = subprocess.run(
                ['journalctl', '--user', '-b', '_COMM=gnome-shell', '-o', 'cat', '--no-pager', '-n', '5',
                 '--grep=^(loading (user|default) theme|RTD: restored the User Themes stylesheet)'],
                capture_output=True, text=True, errors='replace', timeout=4)
            if not log.returncode:
                report['recent_theme_loads'] = log.stdout.splitlines()
        except (OSError, subprocess.TimeoutExpired):
            pass  # The journal is optional, not an installation prerequisite.
    return report


def enable_recovery(studio):
    """Explicit, per-account opt-in. Reuse normal extension activation and Undo."""
    bundle = Path(__file__).parent / 'unlock-recovery'
    metadata = json.loads((bundle / 'metadata.json').read_text())
    version = shell_version()
    if not compatible(metadata, RECOVERY, version):
        raise ValueError(f'Unlock recovery does not support GNOME {version}.')
    report = shell_status(studio)
    if report['conflicting_extensions']:
        raise ValueError('Another extension controls the Shell theme. Reapply your theme in Customize '
                         'and resolve the conflict before enabling recovery.')
    if not report['expected_stylesheet']:
        raise ValueError('Select an installed GNOME Shell theme in Customize before enabling recovery.')
    target = roots(studio.data)[0] / RECOVERY
    studio.safe(target)
    if target.is_symlink() or (target.exists() and any(
            not (target / file).is_file() or (target / file).is_symlink()
            or (target / file).read_bytes() != (bundle / file).read_bytes()
            for file in ('extension.js', 'metadata.json'))):
        raise ValueError(f'Will not overwrite a different extension at {target}. Move it aside and retry.')
    if report['unlock_recovery_active'] and report['active']:
        return 'Shell theme recovery is already active.'
    if not requirements.confirm('Install and enable RTD Shell Theme Recovery for your account? '
                                'This enables User Themes and checks its stylesheet once after unlocking. '
                                'GNOME may require one sign-out to discover the extension.'):
        raise requirements.Cancelled('Unlock recovery cancelled. No settings changed.')
    prepare(studio, [USER_THEMES])
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            staged = Path(tmp) / RECOVERY
            shutil.copytree(bundle, staged)
            staged.rename(target)
    requested = [USER_THEMES, RECOVERY]
    return studio.transaction(activation(studio.settings, requested), required_extensions=requested,
                              success='Shell theme recovery enabled.')


def shell_version():
    """Read the installed GNOME Shell version."""
    result = command('gnome-shell', '--version')
    match = re.search(r'(\d+)(?:\.(\d+))?', result)
    if not match:
        raise ValueError(f'Cannot determine GNOME Shell version: {result}')
    return match[1] if int(match[1]) >= 40 else match[0]


def command(*args, **kwargs):
    """Run an extension management command."""
    requirements.require(args[0])
    try:
        result = subprocess.run(args, text=True, capture_output=True, timeout=60, **kwargs)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f'Cannot run {args[0]}: {error}') from error
    if result.returncode:
        raise ValueError(f'{" ".join(args)} failed: {result.stderr.strip()}')
    return result.stdout


def compatible(metadata, uuid, version):
    """Check the release against the active Shell version."""
    return (isinstance(metadata, dict) and metadata.get('uuid') == uuid
            and isinstance(metadata.get('shell-version'), list) and version in metadata['shell-version'])


def usable_cache(schemas, uuid):
    """Check whether a cached bundle can be reused."""
    if not (schemas / 'gschemas.compiled').is_file():
        return False
    from gi.repository import Gio, GLib
    try:
        source = Gio.SettingsSchemaSource.new_from_directory(str(schemas), None, False)
    except GLib.Error:
        return False
    return uuid not in SCHEMAS or source.lookup(SCHEMAS[uuid][0], False) is not None


def installed(data, uuid, version):
    """Look up the installed extension version."""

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
        if schemas.is_dir() and not usable_cache(schemas, uuid):
            if index or path.is_symlink() or schemas.is_symlink():
                return None
            if any(schemas.glob('*.gschema.xml')):
                command('glib-compile-schemas', str(schemas))
                if not usable_cache(schemas, uuid):
                    return None
            elif not any(schemas.iterdir()):
                schemas.rmdir()  # An empty directory hides distro-wide schemas.
            else:
                return None
        return path


def fetch(url, limit):
    """Download extension data from the selected source."""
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
    if not requirements.confirm(f'Install {uuid} from extensions.gnome.org for your account? '
                                'A new login may be needed for this extension.'):
        raise requirements.Cancelled('Extension setup cancelled. Retry the same selection when ready.')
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


class ShellSession:
    """Same session-bus API as Extension Manager, without Shell.Eval or restarts."""
    interface = 'org.gnome.Shell.Extensions'

    def __init__(self):
        """Initialize access to the extensions service."""
        from gi.repository import Gio
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.settings = Gio.Settings.new(SHELL)

    def call(self, method, uuid):
        """Call an extension service method."""
        from gi.repository import Gio, GLib
        try:
            result = self.bus.call_sync(
                self.interface, '/org/gnome/Shell/Extensions', self.interface, method,
                GLib.Variant('(s)', (uuid,)), None, Gio.DBusCallFlags.NONE,
                300000 if method == 'InstallRemoteExtension' else 5000, None)
            return result.unpack()[0]
        except GLib.Error as error:
            raise ValueError(f'{method}: {error.message}') from error

    def install(self, uuid):
        """Install the selected extension release."""
        # Shell's native confirmation dialog installs AND enables immediately.
        # Return activation to its prior state so Studio can snapshot it for
        # Undo, or leave the session unchanged if a later request is cancelled.
        from gi.repository import Gio
        keys = ('enabled-extensions', 'disabled-extensions')
        before = {key: self.settings.get_strv(key) for key in keys}
        try:
            result = self.call('InstallRemoteExtension', uuid)
            if result == 'cancelled':
                raise requirements.Cancelled('GNOME extension installation cancelled. Apply the same look again when ready.')
            if result != 'successful':
                raise ValueError(f'GNOME could not install {uuid}: {result}')
            # InstallRemoteExtension returns while an asynchronous enable can
            # still be running. Never race that first load with a disable.
            if not self.settings.get_boolean('disable-user-extensions'):

                for _ in range(20):
                    if self.call('GetExtensionInfo', uuid).get('state') in (1, 3, 4):
                        break
                    time.sleep(.1)

        finally:
            Gio.Settings.sync()

            for key, original in before.items():
                current = self.settings.get_strv(key)
                if (uuid in current) != (uuid in original):
                    restored = [u for u in current if u != uuid]
                    if uuid in original:
                        restored.insert(original.index(uuid), uuid)
                    if not self.settings.set_strv(key, restored):
                        from studio import StudioError
                        raise StudioError(f'Could not restore {key} after installing {uuid}.')

            Gio.Settings.sync()


def desktop_session(data=None):
    """Keep both D-Bus and command-line activation out of isolated profiles."""
    import pwd
    if (os.getenv('GSETTINGS_BACKEND', 'dconf') != 'dconf'
            or Path.home() != Path(pwd.getpwuid(os.getuid()).pw_dir)
            or not os.getenv('DBUS_SESSION_BUS_ADDRESS')):
        return False
    from gi.repository import GLib
    return data is None or data == Path(GLib.get_user_data_dir())


def live_shell(data=None):
    """Check whether a live Shell session can accept changes."""
    if not desktop_session(data):
        return None
    from gi.repository import Gio, GLib
    if not Gio.SettingsSchemaSource.get_default().lookup(SHELL, True):
        return None
    try:
        session = ShellSession()
        session.call('GetExtensionInfo', USER_THEMES)
        return session
    except (GLib.Error, ValueError):
        return None


def resolve(data, uuid, version, session):
    """Resolve an extension compatible with this desktop."""
    path = installed(data, uuid, version)
    local = roots(data)[0] / uuid
    if path:
        # A distro package installed during this session may be on disk but
        # absent from Shell's registry. Only Shell can register it live. Never
        # use its downloader over an existing user copy.
        if (not session or path == local or uuid not in IDS
                or session.call('GetExtensionInfo', uuid)):
            return path
    if uuid not in IDS:
        raise ValueError('Not a supported extension.')
    if session:
        if (session.settings.props.settings_schema.has_key('allow-extension-installation')
                and not session.settings.get_boolean('allow-extension-installation')):
            if path:
                return path
            raise ValueError('Extension installation is disabled by GNOME policy.')
        # Do not unpack over a local copy. Updating a loaded version may
        # require a new login; the staged installer preserves the old files.
        if (os.getenv('RTD_NONINTERACTIVE') != '1' and not local.exists() and not local.is_symlink()
                and not session.call('GetExtensionInfo', uuid)):
            try:
                session.install(uuid)
            except ValueError:
                if path:
                    return path  # Installed system copy is usable at the next login.
                # The native downloader can be unavailable even when HTTPS
                # works. Ask before staging a verified per-user copy below.
                # Cancelled is deliberately not caught here.
            path = installed(data, uuid, version)
            if path:
                return path
    return install(data, uuid, version)


def ensure(data, requested):
    """Prepare the required extensions for the selected layout."""
    if os.geteuid() == 0:
        raise ValueError('Install GNOME extensions as your desktop user.')
    version = shell_version()
    session = live_shell(data)
    paths = {}

    for uuid in requested:
        try:
            paths[uuid] = resolve(data, uuid, version, session)
        except (ValueError, OSError, zipfile.BadZipFile) as error:
            raise ValueError(f'Cannot install {uuid} for GNOME {version}: {error}') from error

    return paths


def prepare(studio, requested):
    """Resolve the selected extensions and verify their configuration is usable."""
    from studio import Settings
    ensure(studio.data, requested)
    if not isinstance(studio.settings, Settings):
        return
    studio.settings.load_shell_schema()

    for uuid in requested:
        schema, key = SCHEMAS[uuid]
        if not studio.settings.has(schema, key):
            # A package can ship extension.js but omit the settings schema.
            install(studio.data, uuid, shell_version())
            studio.settings.load_shell_schema()
            if not studio.settings.has(schema, key):
                raise ValueError(f'{uuid} still lacks {schema} / {key}. Check the extension package and retry.')


def theme_conflicts(settings):
    """Only these known controllers overwrite the Shell theme on activation."""
    from gi.repository import GLib

    def entries(key):
        """Read extension records for this session."""
        if not settings.has(SHELL, key):
            return []
        return GLib.Variant.parse(None, settings.get(SHELL, key), None, None).unpack()

    enabled = set(entries('enabled-extensions')) - set(entries('disabled-extensions'))
    return [uuid for uuid in THEME_CONTROLLERS if uuid in enabled]


def wait_for_controllers(controllers):
    """Wait for layout controllers to become available."""
    # Accent user theme writes Adwaita during disable(). Wait for that write
    # before committing the chosen name, including when a dock is also changed.
    session = live_shell()
    if not session:
        return

    for _ in range(50):
        pending = [uuid for uuid in controllers
                   if session.call('GetExtensionInfo', uuid).get('state') in (1, 7, 8)]
        if not pending:
            return
        time.sleep(.1)

    raise ValueError('GNOME did not finish disabling: ' +
                     ', '.join(THEME_CONTROLLERS[uuid] for uuid in pending))


def activation(settings, requested, previous=None, *, controllers=()):
    """Return ordinary appearance changes, so undo also restores the layout."""
    from gi.repository import GLib

    def current(key):
        """Read the current extension state."""
        return GLib.Variant.parse(None, settings.get(SHELL, key), None, None).unpack()

    conflict = set()
    if PANEL in requested or DOCK in requested:
        conflict = {PANEL, DOCK, UBUNTU_DOCK} - set(requested)
    changes = []
    if settings.has(SHELL, 'disable-user-extensions') and current('disable-user-extensions'):
        changes.append((SHELL, 'disable-user-extensions', 'false'))
    enabled = current('enabled-extensions') if previous is None else previous
    ubuntu_dock = UBUNTU_DOCK in enabled
    if conflict and not ubuntu_dock:
        session = live_shell()
        if session:
            info = session.call('GetExtensionInfo', UBUNTU_DOCK)
            ubuntu_dock = info.get('enabled', False) or info.get('state') == 1
    enabled = [item for item in enabled if item not in conflict and item not in controllers]
    if settings.has(SHELL, 'disabled-extensions'):
        old_disabled = current('disabled-extensions')
        disabled = [item for item in old_disabled if item not in requested]
        # Ubuntu Dock can be enabled by the session mode, not the user list.
        if conflict and ubuntu_dock:
            disabled.append(UBUNTU_DOCK)
        disabled = list(dict.fromkeys(disabled))
        if disabled != old_disabled:
            changes.append((SHELL, 'disabled-extensions', GLib.Variant('as', disabled).print_(True)))
    enabled = list(dict.fromkeys([*enabled, *requested]))
    # Shell re-enables user-mode extensions in list order after unlock.
    # A panel or dock loading its own stylesheet later can undo User Themes
    # without changing the saved theme name. Keep all other relative ordering.
    if USER_THEMES in requested:
        enabled.remove(USER_THEMES)
        enabled.append(USER_THEMES)
    changes.append((SHELL, 'enabled-extensions', GLib.Variant('as', enabled).print_(True)))
    return changes


def settle(key):
    """Wait for pending Shell changes to settle."""
    # Shell handles the enabled/disabled lists asynchronously. If both signals
    # see the final lists before the first load finishes, extensions may be
    # initialized twice, and fail the next time we switch layouts.
    if key not in ('disabled-extensions', 'disable-user-extensions'):
        return
    session = live_shell()
    if session:

        for _ in range(20):
            dock = session.call('GetExtensionInfo', UBUNTU_DOCK)
            if dock.get('state') not in (1, 7, 8):
                break
            time.sleep(.05)


def _activate_live(session, requested):
    """Ask once per inactive extension and verify the asynchronous result."""
    from studio import StudioError
    attempted = set()

    for _ in range(20):
        states = {uuid: session.call('GetExtensionInfo', uuid) for uuid in requested}
        if all(info.get('state') == 1 for info in states.values()):
            return []

        for uuid, info in states.items():
            state = info.get('state')
            if state == 3:
                detail = info.get('error') or 'Check the extension in GNOME Extensions.'
                raise StudioError(f'GNOME could not start {uuid}: {detail}')
            # An enabled extension can be inactive. Do not retry while Shell
            # is activating/deactivating it, or if it needs a fresh session.
            if state in (2, 6) and uuid not in attempted:
                if not session.call('EnableExtension', uuid):
                    raise StudioError(f'GNOME refused to enable {uuid}. Check GNOME Extensions and retry.')
                attempted.add(uuid)

        if all(not info or info.get('state') in (1, 4) for info in states.values()):
            break
        time.sleep(.15)

    for uuid, info in states.items():
        if info.get('state') in (2, 6) and info.get('enabled') is False:
            raise StudioError(f'{uuid} stayed disabled. Check GNOME Extensions and retry.')

    return [uuid for uuid, info in states.items() if info.get('state') != 1]


def _activate_cli(requested):
    """Older Shells may not expose the extension service on the session bus."""
    if not desktop_session():
        return requested
    try:
        active = command('gnome-extensions', 'list', '--active').splitlines()
        missing = [uuid for uuid in requested if uuid not in active]
        if not missing:
            return []
        known = command('gnome-extensions', 'list').splitlines()
    except ValueError:
        return requested  # No running Shell: GSettings will be read at login.

    for uuid in missing:
        if uuid in known:
            command('gnome-extensions', 'enable', uuid)

    for _ in range(10):
        active = command('gnome-extensions', 'list', '--active').splitlines()
        if all(uuid in active or uuid not in known for uuid in missing):
            break
        time.sleep(.15)

    return [uuid for uuid in missing if uuid not in active]


def status(requested):
    """Report the resulting extension state."""
    session = live_shell()
    if session:
        try:
            pending = _activate_live(session, requested)
        except ValueError:  # D-Bus unavailable; explicit activation failures propagate.
            pending = _activate_cli(requested)
    else:
        pending = _activate_cli(requested)
    if pending:
        return (' Extension activation pending: ' + ', '.join(pending)
                + '. Unlock the desktop if locked. Log out and back in once if newly installed. '
                'If still inactive, check GNOME Extensions for errors.')
    return ''


def panel_colors(style, mode):
    """One palette for Shell, extension-owned task labels and panel background."""
    dark = mode == 'dark'
    if style == 'classic':
        background = '#373b40' if dark else '#c0c0c0'
    else:
        background = '#181818' if dark else '#ededed'
    return background, '#ffffff' if dark else '#111111', '#dddddd' if dark else '#333333'


def desktop_settings(settings, style, mode, icon_path):
    """Only OS Look changes window controls and layout-specific preferences."""
    mac = style == 'mac'
    classic = style == 'classic'
    if mac:
        schema = 'org.gnome.shell.extensions.dash-to-dock'
        values = {'dock-position': "'BOTTOM'", 'extend-height': 'false',
                  'dock-fixed': 'true', 'dash-max-icon-size': '52', 'show-apps-at-top': 'false',
                  'manualhide': 'false', 'autohide': 'false', 'intellihide': 'false',
                  'show-favorites': 'true', 'show-running': 'true', 'show-show-apps-button': 'true',
                  'transparency-mode': "'FIXED'", 'background-opacity': '0.8'}
    else:
        schema = 'org.gnome.shell.extensions.dash-to-panel'
        # Empty per-monitor maps use the single bottom/size defaults on all
        # displays. Keep the original JSON in the same snapshot as the theme.
        background, foreground, minimized = panel_colors(style, mode)
        values = {'panel-position': "'BOTTOM'", 'panel-positions': "'{}'", 'panel-element-positions': "'{}'",
                  'panel-sizes': "'{}'", 'panel-size': '32' if classic else '40',
                  'panel-lengths': "'{}'", 'panel-anchors': "'{}'", 'intellihide': 'false',
                  'stockgs-keep-dash': 'false', 'stockgs-keep-top-panel': 'false',
                  'show-favorites': 'true', 'show-running-apps': 'true',
                  'trans-use-dynamic-opacity': 'false', 'trans-use-custom-gradient': 'false',
                  'group-apps-label-font-color': repr(foreground),
                  'group-apps-label-font-color-minimized': repr(minimized),
                  'group-apps-label-font-size': '12' if classic else '14',
                  'highlight-appicon-hover-border-radius': '0',
                  'highlight-appicon-hover': 'false' if classic else 'true',
                  'show-activities-button': 'false',
                  'group-apps': 'false' if classic else 'true',
                  'trans-use-custom-bg': 'true', 'trans-bg-color': repr(background),
                  'trans-use-custom-opacity': 'true', 'trans-panel-opacity': '1.0'}
        start = (Path(icon_path) / 'places/48/start-here.png' if classic else
                 Path(__file__).parent / 'Media_files' / f'start-{mode}.svg')
        if start.is_file():
            values['show-apps-icon-file'] = repr(str(start.resolve()))
    layout = 'close,minimize,maximize:' if mac else ':minimize,maximize,close'
    changes = [('org.gnome.desktop.wm.preferences', 'button-layout', repr(layout))]
    changes.extend((schema, key, value) for key, value in values.items() if settings.has(schema, key))
    return changes
