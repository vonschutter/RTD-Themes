#!/usr/bin/env python3
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  install_support.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Prepare Theme Studio and offline wallpaper rendering on a live Linux system, never in a redirected --root.
#:: Value:        Verify host tools before creating desktop integrations.
#:: Usage:        Check from the checkout; live package repairs require authorization.
#:: Examples:     python3 modules/Theme-Studio/install_support.py --check
#:: Dependencies: Python 3.10+ and the host package manager.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Prepare Theme Studio and offline wallpaper rendering on a live Linux system, never in a redirected --root.

Called by the standalone and RTD Setup installers after checkout verification.
Resolve missing tools in one native transaction and check the actual commands
again. Only a host with GNOME Shell needs the four layout extensions. Prefer
compatible existing copies, then distribution packages, then GNOME's versioned
bundles. Prepare a local audio player and compatible GTK event support on GNOME.
Do not start Shell, enable a layout, or write a user's settings here.

Run with --check for a read-only report. --ask is for standalone terminals;
the Setup picker already authorizes provisioning as part of Themes.
"""
import argparse
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gnome_extensions as ext
import theme_requirements as requirements

# Indices match theme_requirements.PROVIDERS. Arch is supported by the
# standalone installer in addition to the three managed distribution families.
MANAGERS = {
    'apt-get': (0, '-y', '--no-remove', '--no-install-recommends', 'install'),
    'dnf': (1, '-y', 'install'),
    'yum': (1, '-y', 'install'),
    'zypper': (2, '--non-interactive', 'install', '-y', '--no-recommends'),
    'pacman': (3, '--needed', '--noconfirm', '-S'),
}
GTK = (
    ('python3-gi', 'gir1.2-gtk-4.0', 'gir1.2-adw-1', 'librsvg2-common'),
    ('python3-gobject', 'gtk4', 'libadwaita', 'librsvg2'),
    ('python3-gobject-Gdk', 'typelib-1_0-Gtk-4_0', 'typelib-1_0-Adw-1', 'librsvg-2-2'),
    ('python-gobject', 'gtk4', 'libadwaita', 'librsvg'),
)
ARCH = {'bwrap': 'bubblewrap', 'fc-list': 'fontconfig', 'fc-cache': 'fontconfig',
        'fc-scan': 'fontconfig', 'xmllint': 'libxml2', 'sassc': 'sassc',
        'glib-compile-resources': 'glib2', 'glib-compile-schemas': 'glib2',
        'gsettings': 'glib2', 'gnome-extensions': 'gnome-shell'}
EXTENSIONS = {
    ext.USER_THEMES: ('User Themes', 'gnome-shell-extension-user-theme'),
    ext.PANEL: ('Dash to Panel', 'gnome-shell-extension-dash-to-panel'),
    ext.DOCK: ('Dash to Dock', 'gnome-shell-extension-dash-to-dock'),
    ext.APPS_MENU: ('Apps Menu', 'gnome-shell-extension-apps-menu'),
}
LOCAL = Path('/usr/local/share/gnome-shell/extensions')
SYSTEM = Path('/usr/share/gnome-shell/extensions')
MARKER = '.rtd-extension.json'


# ---------- Software: probe what Studio will actually invoke ----------
def gtk_ready():
    """Probe the GTK runtime without changing the host."""
    code = """import gi, sys
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gio, GLib, GdkPixbuf
sys.exit(not any(fmt.get_name() == 'svg' for fmt in GdkPixbuf.Pixbuf.get_formats()))"""
    return subprocess.run([sys.executable, '-I', '-B', '-c', code],
                          stderr=subprocess.DEVNULL, check=False).returncode == 0


def missing_packages(manager, gnome):
    """List unmet native package requirements."""
    index = MANAGERS[manager][0]
    packages = [] if gtk_ready() else list(GTK[index])
    if not requirements.available('pillow'):
        packages.append('python-pillow' if index == 3 else requirements.PROVIDERS['pillow'][index])
    commands = ['bwrap', 'gsettings', 'glib-compile-schemas', 'fc-list', 'fc-cache', 'fc-scan']
    if gnome:
        commands.append('gnome-extensions')
        if not any(requirements.system_tool(name) for name in ('pw-play', 'paplay', 'canberra-gtk-play')):
            packages.append(('pulseaudio-utils', 'pulseaudio-utils', 'pulseaudio-utils', 'libpulse')[index])
    # The catalog contains executable names, never arbitrary package-manager flags.

    for entry in json.loads((HERE / 'catalog.json').read_text()):
        commands.extend(entry.get('requires', []))

    for cmd in dict.fromkeys(commands):
        if not requirements.system_tool(cmd):
            packages.append(ARCH[cmd] if index == 3 else requirements.PROVIDERS[cmd][index])

    return list(dict.fromkeys(packages))


def compatibility_packages(manager):
    """Prefer installed GTK engines and event modules; check package availability before adding extras."""
    index = MANAGERS[manager][0]
    packages = []
    if requirements.system_tool('gnome-shell'):
        patterns = ('lib*/gtk-3.0/modules/libcanberra-gtk*.so', 'lib/*/gtk-3.0/modules/libcanberra-gtk*.so')
        if not any(path.is_file() for pattern in patterns for path in Path('/usr').glob(pattern)):
            packages.append(('libcanberra-gtk3-module', 'libcanberra-gtk3', 'libcanberra-gtk3-module',
                             'libcanberra')[index])
    engines = ('lib*/gtk-2.0/*/engines/libmurrine.so', 'lib/*/gtk-2.0/*/engines/libmurrine.so')
    if not any(path.is_file() for pattern in engines for path in Path('/usr').glob(pattern)):
        packages.append(('gtk2-engines-murrine', 'gtk-murrine-engine',
                         'gtk2-engine-murrine', 'gtk-engine-murrine')[index])
    if index != 2 and not Path('/usr/share/themes/Adwaita/gtk-2.0/gtkrc').is_file():
        packages.append('gnome-themes-extra')
    return packages


def install_packages(manager, packages):
    """Retry a busy SUSE package database; do not interrupt another installer."""
    args = [manager, *MANAGERS[manager][1:], *packages]
    env = dict(os.environ, DEBIAN_FRONTEND='noninteractive')

    for attempt in range(15):
        rc = subprocess.run(args, stdin=subprocess.DEVNULL, env=env, check=False).returncode
        if not rc:
            return True
        if manager == 'zypper' and rc == 7:
            time.sleep(2)
        elif manager == 'apt-get' and not attempt:
            if subprocess.run([manager, 'update'], env=env, check=False).returncode:
                return False
        else:
            return False

    return False


def available(manager, package):
    """Avoid attempting nonexistent extension RPMs or refreshing every package."""
    query = {
        'apt-get': ['apt-cache', 'show', package],
        'dnf': ['dnf', '-q', 'list', '--available', package],
        'yum': ['yum', '-q', 'list', 'available', package],
        'zypper': ['zypper', '--non-interactive', '--no-refresh', 'search', '-x', '-t', 'package', package],
        'pacman': ['pacman', '-Si', package],
    }[manager]
    try:
        result = subprocess.run(query, capture_output=True, timeout=35, check=False)
        return not result.returncode and package.encode() in result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


# ---------- Extension inventory: no activation or desktop session required ----------
def usable(path, uuid, version):
    """Check Shell compatibility, executable content and the actual settings key."""
    try:
        metadata = json.loads((path / 'metadata.json').read_text())
        if not ext.compatible(metadata, uuid, version) or not (path / 'extension.js').is_file():
            return False
        schema, key = ext.SCHEMAS[ext.DOCK if uuid == ext.UBUNTU_DOCK else uuid]
        schemas = path / 'schemas'
        args = ['gsettings']
        if schemas.is_dir():
            if not ext.usable_cache(schemas, ext.DOCK if uuid == ext.UBUNTU_DOCK else uuid):
                return False
            args.extend(['--schemadir', str(schemas)])
        result = subprocess.run([*args, 'list-keys', schema], capture_output=True, text=True,
                                env=dict(os.environ, GSETTINGS_BACKEND='memory'), check=False)
        return not result.returncode and key in result.stdout.splitlines()
    except (ImportError, ValueError, OSError, KeyError):
        return False


def ready(uuid, version):
    """Check whether the requested runtime is usable."""
    # Ubuntu Dock already implements the dock. Reuse it rather than
    # provisioning a second copy of the same Shell controller.
    if uuid == ext.DOCK:

        for folder in (LOCAL, SYSTEM):
            ubuntu = folder / ext.UBUNTU_DOCK
            if ubuntu.exists() and usable(ubuntu, ext.UBUNTU_DOCK, version):
                return True

    # A stale local installation takes precedence over a distro copy.

    for folder in (LOCAL, SYSTEM):
        if (folder / uuid).exists():
            return usable(folder / uuid, uuid, version)

    return False


class GNOMERedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Validate the redirect target before following it."""
        url = urllib.parse.urlsplit(newurl)
        if url.scheme != 'https' or url.hostname not in ('extensions.gnome.org', 'cdn.extensions.gnome.org'):
            raise ValueError('Refused a redirect outside GNOME Extensions')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit):
    """Read the requested resource with bounded retries."""
    with urllib.request.build_opener(GNOMERedirect()).open(url, timeout=30) as response:
        payload = response.read(limit + 1)
    if len(payload) > limit:
        raise ValueError('Oversized extension download')
    return payload


def unpack(payload, dest, uuid, version):
    """Extract data only. Never run downloaded scripts or trust archive modes."""
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        entries = archive.infolist()
        if len(entries) > 4096 or sum(item.file_size for item in entries) > 128 * 2**20:
            raise ValueError('Oversized extension archive')

        for item in entries:
            relative = Path(item.filename)
            kind = stat.S_IFMT(item.external_attr >> 16)
            if (not relative.parts or relative.is_absolute() or '..' in relative.parts
                    or kind not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise ValueError('Unsafe extension archive entry')
            output = dest / relative
            if item.is_dir():
                output.mkdir(parents=True, exist_ok=True)
            else:
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open('xb') as stream:
                    stream.write(archive.read(item))
                output.chmod(0o644)

    if not ext.compatible(json.loads((dest / 'metadata.json').read_text()), uuid, version):
        raise ValueError('Wrong extension UUID or GNOME version')
    # Rebuild from source rather than using a downloaded binary schema cache.
    schemas = dest / 'schemas'
    if not any(schemas.glob('*.gschema.xml')):
        raise ValueError('Missing GNOME extension settings')
    (schemas / 'gschemas.compiled').unlink(missing_ok=True)
    subprocess.run(['glib-compile-schemas', '--strict', schemas], check=True)
    if not usable(dest, uuid, version):
        raise ValueError('Extension verification failed')


def install_extension(uuid, version):
    """Publish a verified, compatible copy without replacing unrelated extensions."""
    target = LOCAL / uuid
    if LOCAL.resolve() != LOCAL or target.is_symlink():
        raise ValueError(f'Redirected extension path: {target}')
    original = target.stat() if target.exists() else None
    if original:
        marker = target / MARKER
        if (not marker.is_file() or marker.is_symlink() or
                json.loads(marker.read_text()).get('uuid') != uuid):
            raise ValueError(f'Preserving an incompatible local extension: {target}')
    info = json.loads(fetch(f'{ext.SITE}/extension-info/?pk={ext.IDS[uuid]}', 2**20))
    tag = info.get('shell_version_map', {}).get(version, {}).get('pk')
    if info.get('uuid') != uuid or type(tag) is not int:
        raise ValueError(f'No release for GNOME Shell {version}')
    payload = fetch(f'{ext.SITE}/download-extension/{uuid}.shell-extension.zip?version_tag={tag}', 32 * 2**20)
    LOCAL.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LOCAL.parent, prefix='.rtd-ext-') as tmp:
        stage = Path(tmp) / 'new'
        stage.mkdir()
        unpack(payload, stage, uuid, version)
        (stage / MARKER).write_text(json.dumps(dict(uuid=uuid, tag=tag, shell=version)))
        backup = Path(tmp) / 'old'
        if target.is_symlink() or (target.stat() if target.exists() else None) != original:
            raise ValueError(f'Extension changed while downloading: {target}')
        if original:
            target.rename(backup)
        try:
            stage.rename(target)
        except BaseException:
            if backup.exists():
                backup.rename(target)
            raise


def install_reader(*, ask):
    """Retry only after all available archive readers have failed on a real pack."""
    manager = next((name for name in MANAGERS if requirements.system_tool(name)), None)
    if not manager:
        raise ValueError('No supported package manager to install bsdtar')
    index = MANAGERS[manager][0]
    primary = 'libarchive' if index == 3 else requirements.PROVIDERS['bsdtar'][index]
    alternate = ('gir1.2-gnomeautoar-0.1', 'gnome-autoar', 'typelib-1_0-GnomeAutoar-0_1', 'gnome-autoar')[index]

    for package in (primary, alternate):
        if ask:
            with open('/dev/tty', 'w') as terminal:
                print(f'Install {package} to unpack the icon packs? [y/N] ', file=terminal, flush=True)
            with open('/dev/tty') as terminal:
                if terminal.readline().strip().lower() not in ('y', 'yes'):
                    raise ValueError('Installation cancelled; no theme was applied.')
        if not install_packages(manager, [package]):
            continue
        if package == primary:
            if requirements.system_tool('bsdtar'):
                return
        else:
            # The caller verifies the fallback by extracting the original archives again.
            return

    raise ValueError(f'Could not install {primary} or {alternate}; check enabled repositories and retry.')


def prepare(*, check=False, ask=False):
    """Only provisioning runs as root. Do not install GNOME on other desktops."""
    if sys.version_info < (3, 10):
        raise ValueError('Theme Studio requires the distribution Python 3.10+ with PyGObject.')
    manager = next((name for name in MANAGERS if requirements.system_tool(name)), None)
    if not manager:
        raise ValueError('No supported native package manager found')
    gnome = bool(requirements.system_tool('gnome-shell'))
    packages = missing_packages(manager, gnome)
    version = ext.shell_version() if gnome else None
    missing = [uuid for uuid in EXTENSIONS if version and not ready(uuid, version)]
    extras = [] if check else [p for p in compatibility_packages(manager) if available(manager, p)]
    if not packages and not missing and not extras:
        print('Theme Studio software and applicable extensions are ready.')
        return
    if packages:
        print('Theme Studio packages: ' + ', '.join(packages), flush=True)
    if extras:
        print('GTK compatibility and event sounds: ' + ', '.join(extras), flush=True)
    if missing:
        print('GNOME Shell ' + version + ': ' + ', '.join(EXTENSIONS[u][0] for u in missing) +
              ' (system packages or extensions.gnome.org; installed, not enabled)', flush=True)
    if check:
        raise ValueError('Theme Studio prerequisites are incomplete')
    if os.geteuid() != 0:
        raise ValueError('Use the Theme Studio installer to prepare these system requirements.')
    if ask:
        with open('/dev/tty', 'w') as terminal:
            terminal.write('Install these requirements and continue? [y/N] ')
            terminal.flush()
        with open('/dev/tty', 'r') as terminal:
            if terminal.readline().strip().lower() not in ('y', 'yes'):
                raise ValueError('Installation cancelled; no theme was applied.')
    if packages:
        install_packages(manager, packages)
        still_missing = missing_packages(manager, gnome)
        if still_missing:
            raise ValueError('Check enabled repositories for ' + ', '.join(still_missing))
    if extras:
        install_packages(manager, extras)

        for package in compatibility_packages(manager):
            if package in extras:
                print(f'Optional GTK support unavailable: {package}', file=sys.stderr)

    for uuid in missing:
        name, provider = EXTENSIONS[uuid]
        if ready(uuid, version):
            continue
        candidates = [provider]
        if uuid in (ext.USER_THEMES, ext.APPS_MENU) and manager in ('apt-get', 'pacman'):
            candidates.append('gnome-shell-extensions')

        for package in candidates:
            if available(manager, package):
                install_packages(manager, [package])
                if ready(uuid, version):
                    break

        if not ready(uuid, version):
            try:
                install_extension(uuid, version)
            except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
                # A temporary outage or unsupported Shell must not strand an
                # unattended OS build. Studio can retry per user on Apply.
                print(f'{name} deferred: {error}. Retry in Theme Studio when applying that look.', file=sys.stderr)
                continue
        print(f'{name} verified for Shell {version}. Sign out and back in if it is not listed yet.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--ask', action='store_true')
    args = parser.parse_args()
    if not args.check:
        os.umask(0o022)
        os.environ['PATH'] = requirements.SYSTEM_PATH
    try:
        prepare(check=args.check, ask=args.ask)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f'Theme Studio: {error}')
