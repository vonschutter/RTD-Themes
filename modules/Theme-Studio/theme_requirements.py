#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  theme_requirements.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Resolve a selected theme's requirements without running the theme as root.
#:: Value:        Resume the selected operation after verifying a repaired dependency.
#:: Usage:        Check a required tool; approved package changes may need sudo.
#:: Examples:     python3 modules/Theme-Studio/theme_requirements.py bsdtar
#:: Dependencies: Python 3.10+ and the host package manager.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Resolve a selected theme's requirements without running the theme as root.

Called by Studio or directly: python3 theme_requirements.py bsdtar.
Use pillow for local wallpaper processing (JPEG and PNG support).
Use nautilus-python instead of bsdtar to prepare the optional Files extension.
Requires Python 3 and a supported system package manager. In unattended
mode (RTD_NONINTERACTIVE=1) dependency repairs use sudo -n, never a dialog.
An already elevated OEM task still checks consent but does not elevate twice.
Only distro package-manager commands and the package names listed here cross
the privilege boundary. Downloads, extraction and settings stay in the user's
existing workflow, so successful setup resumes the exact selection.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

# Studio supplies a main-thread dialog to its installation worker.
dialog = threading.local()


class Cancelled(Exception):
    """The user declined setup or cancelled the administrator prompt."""


# Executable -> package provider for APT, DNF/Yum and Zypper, respectively.
PROVIDERS = {
    'pillow': ('python3-pil', 'python3-pillow', 'python3-Pillow'),
    'nautilus-python': ('python3-nautilus', 'nautilus-python', 'nautilus-extension-python'),
    'canberra-gtk-play': ('gnome-session-canberra', 'libcanberra-gtk3', 'libcanberra-gtk3-0'),
    **{tool: ('fontconfig',) * 3 for tool in ('fc-list', 'fc-cache', 'fc-scan')},
    **{tool: (tool,) * 3 for tool in ('starship', 'bash', 'zsh', 'xterm', 'gnome-terminal', 'tilix', 'ptyxis')},
    'bsdtar': ('libarchive-tools', 'bsdtar', 'bsdtar'),
    'gsettings': ('libglib2.0-bin', 'glib2', 'glib2-tools'),
    'gnome-extensions': ('gnome-shell', 'gnome-shell', 'gnome-shell'),
    'gnome-shell': ('gnome-shell', 'gnome-shell', 'gnome-shell'),
    'glib-compile-schemas': ('libglib2.0-bin', 'glib2', 'glib2-tools'),
    'glib-compile-resources': ('libglib2.0-dev-bin', 'glib2-devel', 'glib2-devel'),
    'bwrap': ('bubblewrap', 'bubblewrap', 'bubblewrap'),
    'xmllint': ('libxml2-utils', 'libxml2', 'libxml2-tools'),
    'sassc': ('sassc', 'sassc', 'sassc'),
}
MANAGERS = (
    ('/usr/bin/apt-get', '-y', '--no-remove', '--no-install-recommends', 'install'),
    ('/usr/bin/dnf', '-y', 'install'),
    ('/usr/bin/zypper', '--non-interactive', 'install', '--no-recommends'),
)
SYSTEM_PATH = '/usr/bin:/bin:/usr/sbin:/sbin'


def system_tool(name):
    """Look up a required host utility."""
    return shutil.which(name, path=SYSTEM_PATH)


def confirm(message, *, title='Install theme requirements?', action='Install and continue'):
    """Ask before changing installed software."""
    if os.getenv('RTD_NONINTERACTIVE') == '1':
        return True
    if hasattr(dialog, 'confirm'):
        return dialog.confirm(message, title=title, action=action)
    if sys.stdin.isatty():
        print(message, file=sys.stderr)
        return input(f'{action}? [y/N] ').strip().lower() in ('y', 'yes')
    if os.getenv('DISPLAY') or os.getenv('WAYLAND_DISPLAY'):

        for name, args in (
            ('zenity', ['--question', '--title=' + title, '--ok-label=' + action,
                        '--cancel-label=Cancel', '--text=' + message]),
            ('kdialog', ['--title', title, '--yesno', message]),
            ('yad', ['--title=' + title, '--button=Cancel:1', '--button=' + action + ':0',
                     '--text=' + message]),
        ):
            tool = system_tool(name)
            if tool:
                return subprocess.run([tool, *args], check=False).returncode == 0

        # Standalone prompts can fall back to GTK without an external dialog tool.
        try:
            import gi
            gi.require_version('Gtk', '3.0')
            from gi.repository import Gtk
        except (ImportError, ValueError):
            pass
        else:
            if Gtk.init_check()[0]:
                question = Gtk.MessageDialog(text=title, message_type=Gtk.MessageType.QUESTION)
                question.format_secondary_text(message)
                question.add_buttons('Cancel', Gtk.ResponseType.CANCEL, action, Gtk.ResponseType.OK)
                try:
                    return question.run() == Gtk.ResponseType.OK
                finally:
                    question.destroy()
    raise ValueError(message + ' Open Theme Studio Plus! in a desktop session or terminal to confirm.')


def available(command):
    """Probe the requested capability."""
    if command == 'pillow':
        try:
            from PIL import Image, ImageFilter, features
            return features.check('jpg') and features.check('zlib') and hasattr(ImageFilter, 'GaussianBlur')
        except ImportError:
            return False
    if command != 'nautilus-python':
        return bool(shutil.which(command))
    # This package is a shared library, not a command on PATH. Ensure the
    # Nautilus 4 introspection bindings and extension loader are both present.
    libraries = ('lib*', 'lib/*-linux-*')
    if not any(path.is_file() for folder in libraries for path in
               Path('/usr').glob(folder + '/nautilus/extensions-4/libnautilus-python.so')):
        return False
    return subprocess.run(['/usr/bin/python3', '-I', '-B', '-c',
                           'import gi; from gi.repository import Nautilus; '
                           'assert Nautilus._version.startswith("4.") and Nautilus.MenuProvider'],
                          stderr=subprocess.DEVNULL, check=False).returncode == 0


def require(*commands):
    """Resolve a missing requirement and verify it before continuing."""
    missing = [cmd for cmd in dict.fromkeys(commands) if not available(cmd)]
    if not missing:
        return
    if any(cmd not in PROVIDERS for cmd in missing):
        raise ValueError('No verified package mapping for: ' + ', '.join(missing))

    for index, manager in enumerate(MANAGERS):
        if os.access(manager[0], os.X_OK):
            break
    else:
        if not system_tool('yum'):
            raise ValueError('No supported package manager for: ' + ', '.join(missing))
        index, manager = 1, (system_tool('yum'), '-y', 'install')

    packages = list(dict.fromkeys(pkg for cmd in missing for pkg in PROVIDERS[cmd][index].split()))
    terminal = sys.stdin.isatty() and not hasattr(dialog, 'confirm')
    unattended = os.getenv('RTD_NONINTERACTIVE') == '1'
    admin = None if os.geteuid() == 0 else system_tool('sudo' if terminal or unattended else 'pkexec')
    names = ', '.join(packages)
    if os.geteuid() != 0 and not admin:
        raise ValueError(f'No authorization helper is available. Ask an administrator to install {names}, then retry.')
    if not confirm(f'This selection needs {names}. Install from your configured repositories and continue? '
                   'Only package installation needs administrator access.'):
        raise Cancelled('Setup cancelled. Your selection is unchanged.')
    elevate = ([admin, '-n'] if unattended else [admin]) if admin else []
    result = subprocess.run([*elevate, *manager, *packages], stdin=subprocess.DEVNULL if unattended else None,
                            stdout=subprocess.PIPE,
                            stderr=None if terminal else subprocess.STDOUT,
                            text=True, errors='replace', check=False)
    if result.returncode == 126:
        raise Cancelled('Authorization cancelled. Your selection is unchanged.')
    if result.returncode or any(not available(cmd) for cmd in missing):
        details = (result.stdout or '').strip()[-800:]
        raise ValueError(f'Could not prepare {names}. Check authorization and the package repositories, '
                         f'then retry the same selection.\n{details}')

if __name__ == '__main__':
    try:
        require(*sys.argv[1:])
    except Cancelled as error:
        print(error, file=sys.stderr)
        sys.exit(125)
    except (ValueError, OSError) as error:
        sys.exit(str(error))
