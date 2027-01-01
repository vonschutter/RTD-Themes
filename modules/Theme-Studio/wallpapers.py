#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  wallpapers.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Browse RTD pictures and create native GNOME slideshows with no background process.
#:: Value:        Select a picture or rotation without copying the entire library.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Browse RTD pictures and create native GNOME slideshows with no background process.

Use the Wallpapers tab or rtd-theme-studio slideshow --category Nature --minutes 15.
Use slideshow ~/Pictures/a.jpg ~/Pictures/b.jpg --shuffle for a personal rotation.
Studio renders offline from local JPEG/PNG masters when the display changes.
The installer uses the same renderer for the system catalog; per-user derivatives
and playlists are created only on application. No network, timer or elevation
is needed for normal use. Python 3.10+, Pillow and Gio are required. Unattended
changes use Studio's existing transaction and Undo.
"""
from datetime import datetime
import hashlib
import math
import os
from pathlib import Path
import pwd
import random
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import presets
from studio import BACKGROUND, StudioError, atomic_json, quote, read_json
import wallpaper_render as renderer

FORMATS = {'.png', '.jpg', '.jpeg', '.svg', '.webp'}
INDEX = renderer.INDEX
SIZE = renderer.SIZE


def display_size():
    """Prefer a live per-monitor mode to a combined virtual desktop or EDID list."""
    override = os.environ.get('RTD_WALLPAPER_SIZE', '')
    if SIZE.fullmatch(override):
        return override
    # The privileged installer cannot open a desktop user's session bus.
    # Ask Mutter as the original user and use physical, not scaled, pixels.
    uid = str(os.geteuid()) if os.geteuid() else os.environ.get('SUDO_UID') or os.environ.get('PKEXEC_UID')
    if uid and uid.isdecimal() and int(uid) and Path(f'/run/user/{uid}/bus').is_socket():
        try:
            prefix = [] if os.geteuid() else ['runuser', '-u', pwd.getpwuid(int(uid)).pw_name, '--']
            probe = """
from gi.repository import Gio
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
service = 'org.gnome.Mutter.DisplayConfig'
_, monitors, logical, _ = bus.call_sync(service, '/org/gnome/Mutter/DisplayConfig', service,
    'GetCurrentState', None, None, Gio.DBusCallFlags.NONE, 1500, None).unpack()
primary = next(item for item in logical if item[4])
for identity, modes, props in monitors:
    for mode in modes:
        if identity[0] == primary[5][0][0] and mode[-1].get('is-current'):
            width, height = (mode[2], mode[1]) if primary[3] % 2 else mode[1:3]
            print(f'{width}x{height}')
"""
            current = subprocess.check_output([*prefix, 'env', f'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus',
                                               sys.executable, '-I', '-B', '-c', probe],
                                              text=True, timeout=4, stderr=subprocess.DEVNULL).strip()
            if SIZE.fullmatch(current):
                return current
        except (KeyError, OSError, subprocess.SubprocessError):
            pass
    if os.environ.get('DISPLAY') and shutil.which('xrandr'):
        try:
            text = subprocess.check_output(['xrandr', '--current'], text=True, timeout=4,
                                           stderr=subprocess.DEVNULL)
            active = re.findall(r' connected (primary )?(\d+x\d+)[+-]', text)
            if active:
                return next((mode for primary, mode in active if primary), active[0][1])
        except (OSError, subprocess.SubprocessError):
            pass

    for connector in sorted(Path('/sys/class/drm').glob('card*-*')):
        try:
            if (connector / 'status').read_text().strip() == 'connected':

                for mode in (connector / 'modes').read_text().splitlines():
                    if SIZE.fullmatch(mode):
                        return mode

        except OSError:
            continue

    return '1920x1080'


def rtd_directory():
    """Keep installed URIs stable and browse the original RTD names from a checkout."""
    root = presets.ROOT
    if (root / 'assets/receipt.json').is_file() or not (root / 'payload').is_dir():
        return root / 'wallpaper'
    return root / renderer.MASTERS / 'RTD'


def for_display(studio, paths):
    """Adapt only selected library pictures, never a user's files or a rendered copy."""
    root = presets.ROOT
    library = root / 'assets/wallpapers'
    masters = root / renderer.MASTERS
    selected = {}
    for path in paths:
        if path.parent == root / 'wallpaper':
            selected[path] = 'RTD/' + path.name
        elif path.is_relative_to(library):
            selected[path] = path.relative_to(library).as_posix()
        elif path.is_relative_to(masters):
            selected[path] = path.relative_to(masters).as_posix()
    if not selected:
        return paths
    size = display_size()
    receipt = read_json(root / 'assets/receipt.json', {})
    if receipt.get('rtd_wallpapers', {}).get('size') == size and not any(
            p.is_relative_to(masters) for p in selected):
        return paths
    images = renderer.catalog(root)['images']
    # A master can have a different file type from a legacy display name.
    sources = {entry.get('source', key): key for key, entry in images.items()}
    destinations, previous, replacements = {}, {}, {}
    for path, key in selected.items():
        if path.is_relative_to(masters):
            key = sources.get(key, key)
        if key not in images:
            continue
        token = renderer.recipe(key, images[key], size)
        dest = studio.safe(studio.assets / 'wallpapers' / token / Path(key).name)
        destinations[key] = replacements[path] = dest
        previous[key] = (dest, read_json(dest.parent / 'receipt.json', {}))
    records = renderer.prepare(root, images, size, destinations, prior=previous)
    for key, record in records.items():
        if record != previous[key][1]:
            atomic_json(destinations[key].parent / 'receipt.json', record)
    return [replacements.get(path, path) for path in paths]


def pictures(folder):
    """Enumerate the available pictures."""
    if not folder.is_dir():
        return []
    return sorted((p for p in folder.iterdir() if p.suffix.lower() in FORMATS and p.is_file()),
                  key=lambda p: p.name.casefold())


def collections():
    """Group wallpapers into selectable collections."""
    root = presets.ROOT
    library = root / 'assets/wallpapers'
    from theme_archives import media_directory
    groups = {'RTD Collection': pictures(rtd_directory()),
              'Plus! 98': pictures(media_directory('wallpaper/Plus98.zip'))}
    if library.is_dir():
        groups.update((d.name, pictures(d)) for d in sorted(library.iterdir()) if d.is_dir())
    elif not (root / 'assets/receipt.json').is_file() and (root / INDEX).is_file():
        for key, entry in renderer.catalog(root)['images'].items():
            category = key.split('/')[0]
            if category != 'RTD':
                groups.setdefault(category, []).append(root / renderer.MASTERS / entry.get('source', key))
    return {name: paths for name, paths in groups.items() if paths}


def slideshow_xml(paths, seconds, fade, *, daily=False, start=None):
    """Build a loop, including the last-to-first transition. The fade is inside each interval."""
    if daily and paths:
        seconds = 86400 / len(paths)
    if len(paths) < 2 or not 0 <= fade < seconds or not math.isfinite(seconds):
        raise StudioError('Choose two or more pictures and an interval longer than the fade.')
    root = ET.Element('background')
    clock = ET.SubElement(root, 'starttime')
    start = start or datetime.now()
    if daily:
        start = start.replace(hour=6, minute=0, second=0)

    for field in ('year', 'month', 'day', 'hour', 'minute', 'second'):
        ET.SubElement(clock, field).text = str(getattr(start, field))

    for index, path in enumerate(paths):
        frame = ET.SubElement(root, 'static')
        ET.SubElement(frame, 'duration').text = str(seconds - fade)
        ET.SubElement(frame, 'file').text = str(path)
        if fade:
            change = ET.SubElement(root, 'transition', type='overlay')
            ET.SubElement(change, 'duration').text = str(fade)
            ET.SubElement(change, 'from').text = str(path)
            ET.SubElement(change, 'to').text = str(paths[(index + 1) % len(paths)])

    ET.indent(root)
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def apply(studio, paths, *, minutes=15, fade=5, shuffle=False, appearance='both', daily=False):
    """Activate the selected wallpaper or slideshow."""
    paths = list(dict.fromkeys(Path(p).expanduser().resolve() for p in paths))
    if not paths:
        raise StudioError('Select a wallpaper or add pictures first.')

    for path in paths:
        if path.suffix.lower() not in FORMATS or not path.is_file() or not os.access(path, os.R_OK):
            raise StudioError(f'Cannot use {path}. Restore the picture or select another one.')

    if not 1 <= minutes <= 1440 or not 0 <= fade <= 30:
        raise StudioError('Choose an interval of 1–1440 minutes and a fade of 0–30 seconds.')
    paths = for_display(studio, paths)
    if shuffle:
        random.shuffle(paths)
    path = paths[0]
    if len(paths) > 1:
        data = slideshow_xml(paths, minutes * 60, fade, daily=daily)
        # New content gets a new URI. Undo and saved looks keep their original playlist.
        path = studio.safe(studio.assets / 'slideshows' / (hashlib.sha256(data).hexdigest() + '.xml'))
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            candidate = Path(temp) / path.name
            candidate.write_bytes(data)
            candidate.replace(path)
    changes = wallpaper_changes(studio, path, appearance)
    if not changes:
        raise StudioError('This desktop does not support the selected wallpaper mode.')
    return studio.transaction(changes, success='Wallpaper applied.' if len(paths) == 1 else
                              f'GNOME is rotating {len(paths)} wallpapers. You can close Studio.')


def wallpaper_changes(studio, path, appearance='both'):
    """Build the settings changes for the selected background."""
    allowed = {'both': ('picture-uri', 'picture-uri-dark'), 'light': ('picture-uri',), 'dark': ('picture-uri-dark',)}
    changes = [(BACKGROUND, key, quote(path.as_uri())) for key in allowed[appearance]
               if studio.settings.has(BACKGROUND, key)]
    if changes and studio.settings.has(BACKGROUND, 'picture-options'):
        changes.append((BACKGROUND, 'picture-options', quote('zoom')))
    return changes
