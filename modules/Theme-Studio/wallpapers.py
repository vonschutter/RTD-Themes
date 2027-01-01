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
The RTD backgrounds and category gallery each select the closest display
size. The installer reuses verified pictures or fetches one size per set via HTTPS
with a noninteractive Git fallback. Full checkouts work offline and can
unpack it into the user's cache. GNOME reads XML and the original files directly.
Python 3.10+, Gio and an archive reader are required. No sudo for personal use;
unattended changes use Studio's existing transaction and Undo, never a timer service.
"""
from datetime import datetime
import hashlib
import http.client
import urllib.request
import json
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
import time
import xml.etree.ElementTree as ET

import presets
from studio import BACKGROUND, StudioError, asset_cache, file_digest, quote, read_json

FORMATS = {'.png', '.jpg', '.jpeg', '.svg', '.webp'}
PAYLOAD = Path('payload/wallpaper/variants')
INDEX = Path('payload/wallpaper/manifest.json')
SIZE = re.compile(r'([1-9][0-9]{2,4})x([1-9][0-9]{2,4})')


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
primary = next(item[5][0][0] for item in logical if item[4])
for identity, modes, props in monitors:
    for mode in modes:
        if identity[0] == primary and mode[-1].get('is-current'):
            print(f'{mode[1]}x{mode[2]}')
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


def nearest(size, choices):
    """Select the image size closest to the requested dimensions."""
    width, height = sorted(map(int, size.split('x')), reverse=True)

    def distance(label):
        """Measure the difference between the candidate and target sizes."""
        w, h = map(int, label.split('x'))
        # Penalize cropping as well as resampling. Prefer downscaling in a tie.
        return (abs(math.log(w / width)) + abs(math.log(h / height)) +
                2 * abs(math.log(w * height / (h * width))), -w * h)

    if not choices or not all(SIZE.fullmatch(k) for k in choices):
        raise StudioError('The wallpaper resolution index is invalid. Repair RTD Themes.')
    return min(choices, key=distance)


def download_pack(path, relative, checksum):
    """Fetch one public blob without a credential helper, checkout change or password prompt."""
    url = f'https://raw.githubusercontent.com/vonschutter/RTD-Themes/main/{relative.as_posix()}'

    for attempt in range(3):
        try:
            print(f'Downloading {relative.parent.name}/{relative.name}…', flush=True)
            with urllib.request.urlopen(url, timeout=60) as response, path.open('wb') as output:
                if not response.url.startswith('https://'):
                    raise StudioError('Refusing an insecure wallpaper download redirect.')

                while chunk := response.read(1024 * 1024):
                    if output.tell() + len(chunk) > 96 * 1024**2:
                        raise StudioError(f'Oversized wallpaper archive: {relative.name}')
                    output.write(chunk)

            if file_digest(path) == checksum:
                return
            reason = 'checksum mismatch or interrupted download'
        except (OSError, http.client.HTTPException) as error:
            reason = str(error)
        if attempt < 2:
            time.sleep(attempt + 1)

    raise StudioError(f'Cannot verify {relative.name} from raw.githubusercontent.com: {reason}')


def materialize(source, size, archives, scratch):
    """Use local packs first. Only the public sparse checkout should ever try HTTPS."""
    if not SIZE.fullmatch(size) or not archives or not all(
            re.fullmatch(r'(?:Collection-\d+|RTD)\.7z', name) for name in archives):
        raise StudioError('Unexpected wallpaper pack name. Repair RTD Themes.')
    folder = source / PAYLOAD / size
    files = {name: folder / name for name in archives}
    missing = [name for name, path in files.items() if not os.path.lexists(path)]
    if not missing:
        return files
    if not (source / '.git/info/sparse-checkout').is_file():
        raise StudioError(f'Missing wallpaper pack for {size}. Restore the checkout and retry.')

    git = ['git', '-c', 'credential.helper=', '-C', str(source)]
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_ASKPASS='')
    origin = subprocess.run([*git, 'remote', 'get-url', 'origin'], env=env, text=True,
                            capture_output=True, check=False).stdout.strip()
    # Do not contact GitHub for --sources or a local test mirror.
    public = origin.removesuffix('.git') == 'https://github.com/vonschutter/RTD-Themes'
    if not public and not (origin.startswith('/') or origin.startswith('file:///')):
        raise StudioError(f'No supported wallpaper source for {size}. Restore the checkout and retry.')
    # Resolve each missing blob independently. Checking out an entire directory
    # would also fetch the other collection, even when it was verified locally or
    # selected a different resolution. Never mutate the caller's sparse checkout.

    for name in missing:
        relative = PAYLOAD / size / name
        path = files[name] = scratch / name
        if public:
            try:
                download_pack(path, relative, archives[name])
                continue
            except StudioError as error:
                print(f'{error}. Trying the staged Git checkout…', file=sys.stderr, flush=True)
                public = False  # Avoid repeating an unavailable transport for every shard.
        try:
            with path.open('wb') as stream:
                subprocess.run([*git, 'cat-file', 'blob', f'HEAD:{relative.as_posix()}'],
                               env=env, stdin=subprocess.DEVNULL, stdout=stream, check=True, timeout=600)
        except (OSError, subprocess.SubprocessError) as error:
            advice = 'the local source mirror' if origin.startswith(('/', 'file:///')) else (
                'access to github.com and raw.githubusercontent.com')
            raise StudioError(f'Could not fetch {size}/{name}. Check {advice}, then retry.') from error

    return files


def select_packs(source, display=None):
    """RTD supports every gallery size plus its own super-ultrawide profile."""
    manifest = read_json(source / INDEX, {})
    variants = manifest.get('rtd', {}).get('variants', {})
    if not variants or any(not isinstance(record, dict) or not all(
            re.fullmatch('[0-9a-f]{64}', str(record.get(k, ''))) for k in ('sha256', 'images_sha256'))
            for record in variants.values()):
        raise StudioError('Invalid RTD wallpaper index. Restore the wallpaper manifest.')
    if 'packs' in manifest and not variants.keys() >= manifest['packs'].keys():
        raise StudioError('The RTD and gallery resolutions do not match. Restore the wallpaper manifest.')
    return manifest, nearest(display or display_size(), variants)


def rtd_hashes(folder):
    """Validate flat, regular media files before registering paths or excluding them from Git."""
    hashes = {}

    for path in folder.iterdir():
        if (path.is_symlink() or not path.is_file() or not path.stat().st_size
                or path.suffix.lower() not in ('.jpg', '.jpeg', '.png')
                or any(c in path.name for c in '\\*?[]\r\n')):
            raise StudioError(f'Invalid RTD wallpaper: {path.name!r}')
        hashes[path.name] = file_digest(path)

    return hashes


def digest_map(hashes):
    """Hash the sorted filename-to-digest mapping independently of insertion order."""
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def stage_rtd(source, destination, manifest, size, *, previous=None, install=False):
    """Stage verified RTD files at their historical paths. Never publish an incomplete pack."""
    import theme_archives
    record = manifest['rtd']['variants'][size]
    count = manifest['rtd']['count']
    if type(count) is not int or count < 1:
        raise StudioError('Invalid RTD wallpaper count.')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        scratch = Path(tmp)
        if previous is not None and not previous.is_symlink() and previous.is_dir():
            photos = pictures(previous)
            if len(photos) == count and not any(p.is_symlink() for p in photos):
                reused = scratch / 'previous'
                reused.mkdir()

                for path in photos:
                    shutil.copyfile(path, reused / path.name)

                hashes = rtd_hashes(reused)
                if digest_map(hashes) == record['images_sha256']:
                    reused.rename(destination)
                    print(f'Reused verified {size} RTD backgrounds.', flush=True)
                    return hashes

        name = 'RTD.7z'
        archive = materialize(source, size, {name: record['sha256']}, scratch)[name]
        if archive.is_symlink() or not archive.is_file():
            raise StudioError(f'Invalid RTD wallpaper archive for {size}.')
        tree = theme_archives.extract(archive, record['sha256'], scratch, install=install)
        hashes = rtd_hashes(tree)
        if len(hashes) != count or digest_map(hashes) != record['images_sha256']:
            raise StudioError(f'Unexpected RTD wallpaper contents for {size}. Repair RTD Themes.')

        for path in tree.iterdir():
            path.chmod(0o644)

        tree.chmod(0o755)
        tree.rename(destination)
        return hashes


def rtd_directory():
    """Use installed files, or lazily cache just the matching RTD archive for a checkout."""
    root = presets.ROOT
    installed = root / 'wallpaper'
    if (root / 'assets/receipt.json').is_file() or not (root / 'payload').is_dir():
        return installed
    manifest, size = select_packs(root)
    token = manifest['rtd']['variants'][size]['images_sha256'][:16]
    cache = asset_cache('wallpapers') / f'RTD-{size}-{token}'
    if not cache.is_dir():
        cache.parent.mkdir(parents=True, exist_ok=True)
        try:
            stage_rtd(root, cache, manifest, size, install=True)
        except OSError:
            if not cache.is_dir():  # Concurrent first launch finished first.
                raise
    return cache


def image_digest(directory):
    """Hash only relative image names and bytes; generated slideshow XML is installation-specific."""
    images = {}

    for category in directory.iterdir():
        if category.is_symlink() or not category.is_dir():
            raise StudioError(f'Invalid wallpaper directory: {category}')

        for image in category.iterdir():
            if image.suffix.lower() not in FORMATS:
                continue
            if image.is_symlink() or not image.is_file():
                raise StudioError(f'Invalid wallpaper file: {image}')
            images[image.relative_to(directory).as_posix()] = file_digest(image)

    return digest_map(images)


def reuse_collection(previous, destination, manifest, size):
    """Reuse even pre-migration installations, never trusting the old receipt or copying XML."""
    expected = manifest['images_sha256'][size]
    if previous.is_symlink() or not previous.is_dir():
        return False
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / 'pictures'

        for category, count in manifest['categories'].items():
            if Path(category).name != category or category in ('.', '..'):
                raise StudioError('Invalid wallpaper category in manifest.')
            folder = previous / category
            if folder.is_symlink() or not folder.is_dir():
                return False
            entries = pictures(folder)
            if len(entries) != count or any(p.is_symlink() for p in entries):
                return False
            target = stage / category
            target.mkdir(parents=True)

            for image in entries:
                shutil.copyfile(image, target / image.name)

        if image_digest(stage) != expected:
            return False
        stage.rename(destination)
    print(f'Reused verified {size} wallpapers. No wallpaper pack download needed.', flush=True)
    return True


def unpack(source, destination, manifest, size, *, install=False):
    """Unpack only verified category/image members, never links or executable material."""
    import theme_archives
    archives = manifest['packs'][size]
    destination.mkdir()
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        files = materialize(source, size, archives, Path(tmp))

        for name, checksum in archives.items():
            archive = files[name]
            if archive.is_symlink() or not archive.is_file():
                raise StudioError(f'Invalid wallpaper archive: {name}')
            stage = theme_archives.extract(archive, checksum, Path(tmp), install=install)

            for category in stage.iterdir():
                if category.is_symlink() or not category.is_dir() or category.name not in manifest['categories']:
                    raise StudioError(f'Unexpected wallpaper category in {name}')
                target = destination / category.name
                target.mkdir(exist_ok=True)

                for image in category.iterdir():
                    path = target / image.name
                    if (image.is_symlink() or not image.is_file() or image.suffix not in FORMATS
                            or path.exists() or not image.stat().st_size):
                        raise StudioError(f'Invalid or repeated picture in {name}: {image.name}')
                    image.rename(path)
                    path.chmod(0o644)

    if {d.name: len(list(d.iterdir())) for d in destination.iterdir()} != manifest['categories']:
        raise StudioError('Incomplete wallpaper collection. Repair RTD Themes and retry.')
    if image_digest(destination) != manifest['images_sha256'][size]:
        raise StudioError(f'Unexpected image contents in {size}. Restore the wallpaper packs and retry.')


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
    manifest = read_json(root / INDEX, {})
    if not library.is_dir() and manifest.get('packs'):
        size = nearest(display_size(), manifest['packs'])
        token = hashlib.sha256(json.dumps(manifest['packs'][size], sort_keys=True).encode()).hexdigest()[:16]
        library = asset_cache('wallpapers') / (size + '-' + token)
        if not library.exists():
            library.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=library.parent) as tmp:
                stage = Path(tmp) / 'collection'
                unpack(root, stage, manifest, size, install=True)
                try:
                    stage.rename(library)
                except OSError:
                    if not library.is_dir():
                        raise
    from theme_archives import media_directory
    original = pictures(rtd_directory())
    # Use the existing display-sized Ubuntu pictures for these six entries.
    # Older saved backgrounds still resolve at their original filenames.

    for i, photo in enumerate(original):
        if photo.stem.startswith('Ubuntu-calendar-'):
            month = photo.stem.removeprefix('Ubuntu-calendar-').title()
            adapted = library / 'Ubuntu' / f'Ubuntu {month} Calendar.png'
            if adapted.is_file():
                original[i] = adapted

    groups = {'RTD Collection': original, 'Plus! 98': pictures(media_directory('wallpaper/Plus98.zip'))}
    if library.is_dir():
        groups.update((d.name, pictures(d)) for d in sorted(library.iterdir()) if d.is_dir())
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
