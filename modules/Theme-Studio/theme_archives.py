#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  theme_archives.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Verify local RTD theme archives for standalone and managed installations.
#:: Value:        Check archive integrity before publishing files.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Verify local RTD theme archives for standalone and managed installations.

Run rtd-theme-studio apply-plus jazz --tint or apply-os win10-light as the
desktop user. Missing packs are staged locally, including RTD-prefixed icon
names when a third-party set occupies the usual location. Requires Python 3
and an archive reader; approved dependency repair may need elevation.
Use --noninteractive before the command to avoid interactive prompts.
The installer expands media ZIPs and renders local wallpaper masters at stable paths.
The shared wallpaper command uses Pillow and the same verified originals. Run plus-themes.sh --gtk, --kde or --fonts for
verified shared assets. No administrator action runs archived installers or
changes an account's appearance. Missing readers require package consent.
"""
import os
from pathlib import Path
import shutil
import stat
import zipfile
import subprocess
import sys
import tempfile

from presets import HERE, ROOT
from studio import StudioError, asset_cache, read_json, file_digest
import theme_requirements as requirements


# Keep installed paths stable: saved slideshows and GNOME settings contain file URIs.
# Keys are relative to payload/. ZIP entries are single file names, never paths.
MEDIA_PACKS = {
    'wallpaper/Plus98.zip': ('modules/Theme-Studio/Media_files/plus98', {'.jpg'}),
    'wallpaper/Classic.zip': ('modules/Theme-Studio/Media_files', {'.svg'}),
    'sound/Events.zip': ('sound', {'.ogg'}),
}


def unpack_media(source, key, destination, record):
    """Expand verified, bounded data only, without overwriting existing files."""
    archive = source / 'payload' / key
    if archive.is_symlink() or not archive.is_file() or file_digest(archive) != record['sha256']:
        raise StudioError(f'Checksum mismatch or missing {key}. Restore the payload and retry.')
    allowed = MEDIA_PACKS[key][1]
    files = []
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        items = bundle.infolist()
        if not items or len(items) != record['count'] or sum(i.file_size for i in items) > 96 * 1024**2:
            raise StudioError(f'Unexpected media size in {key}.')

        for item in items:
            name = item.filename
            if (not stat.S_ISREG(item.external_attr >> 16) or not item.file_size
                    or Path(name).name != name or Path(name).suffix.lower() not in allowed
                    or any(c in name for c in '\\*?[]\r\n')):
                raise StudioError(f'Invalid media file in {key}: {name!r}')
            path = destination / name
            with bundle.open(item) as src, path.open('xb') as dst:
                shutil.copyfileobj(src, dst)
            path.chmod(0o644)
            files.append(path)

    return files


def expand_media(source, destination):
    """Return the standalone receipt for files that used to be tracked individually."""
    catalog = read_json(source / 'modules/Theme-Studio/packs.json', {})['media']
    files = {}

    for key, (folder, _) in MEDIA_PACKS.items():

        for path in unpack_media(source, key, destination / folder, catalog[key]):
            files[path.relative_to(destination).as_posix()] = file_digest(path)

    return files


def media_directory(key):
    """Read installed media directly; never expand files into a developer's checkout."""
    import presets
    root = presets.ROOT
    installed = root / MEDIA_PACKS[key][0]
    if (root / 'assets/receipt.json').is_file() or not (root / 'payload').is_dir():
        return installed
    record = read_json(root / 'modules/Theme-Studio/packs.json', {})['media'][key]
    cache = asset_cache('media') / record['sha256']
    if not cache.is_dir():
        cache.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
            tree = Path(tmp) / 'files'
            unpack_media(root, key, tree, record)
            try:
                tree.rename(cache)
            except OSError:
                if not cache.is_dir():  # Another Studio may have won the race.
                    raise
    return cache


def autoar(archive, dest):
    """Use the desktop archive reader to extract the family."""
    import gi
    gi.require_version("GnomeAutoar", "0.1")
    from gi.repository import Gio, GnomeAutoar
    errors = []
    job = GnomeAutoar.Extractor.new(Gio.File.new_for_path(str(archive)),
                                    Gio.File.new_for_path(str(dest)))
    job.connect("error", lambda _, error: errors.append(str(error)))
    job.start()
    if errors:
        raise StudioError(errors[0])


def unpack_with(tool, archive, dest):
    """Extract the archive with the selected reader."""
    if tool == "GnomeAutoar":
        autoar(archive, dest)
    else:
        command = ([tool, "-xf", str(archive), "-C", str(dest)] if tool == "bsdtar"
                   else [tool, "x", "-y", "-o" + str(dest), "--", str(archive)])
        result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, text=True, errors="replace", check=False)
        if result.returncode:
            raise StudioError(result.stderr.strip()[:300] or f"{tool} exited {result.returncode}")
    root = dest / archive.stem
    if root.is_symlink() or not root.is_dir():
        raise StudioError(f"Missing theme folder: {archive.stem}")
    return root


class MissingReader(StudioError):
    """The standalone bootstrap handles package consent on the controlling TTY."""


def archive_readers(install=True):
    """Only request a package if all installed readers failed on this pack."""
    seen = set()

    for reader in ("bsdtar", "GnomeAutoar", "7zz", "7z", "7za", "7zr"):
        if reader == "GnomeAutoar":
            yield reader
            continue
        command = shutil.which(reader)
        if command and os.path.realpath(command) not in seen:
            seen.add(os.path.realpath(command))
            yield reader

    if not shutil.which("bsdtar"):
        if not install:
            raise MissingReader("No installed reader could unpack this archive. RTD needs bsdtar.")
        requirements.require("bsdtar")
        yield "bsdtar"


def extract(archive, expected, dest, *, install=True):
    """Expand only verified assets. Never run an archive's install scripts."""
    if file_digest(archive) != expected:
        raise StudioError(f"Unexpected contents in {archive.name}. Repair RTD before applying.")
    errors = []
    # Some 7-Zip builds deliberately refuse links used by icon packs. Never
    # disable those protections or publish a partial extraction.

    for reader in archive_readers(install):
        with tempfile.TemporaryDirectory(dir=dest) as work:
            try:
                root = unpack_with(reader, archive, Path(work))
            except (ImportError, ValueError, OSError, StudioError) as error:
                errors.append(f"{reader}: {error}")
                continue
            root.rename(dest / archive.stem)
            return dest / archive.stem

    raise StudioError(f"Could not unpack {archive.name}. Check free space and retry. " + "; ".join(errors))


def deploy(source, target, marker):
    """Reuse an existing valid installation; never overwrite a local theme."""
    if target.exists() or target.is_symlink():
        if not (target / marker).is_file():
            raise StudioError(f"Existing directory is incomplete: {target}")
        return
    if source.is_symlink() or not (source / marker).is_file():
        raise StudioError(f"Missing theme component: {source.name}/{marker}")
    if source.parent.name == "Avengers-GTK-Theme":
        # Old editor backups have no purpose in a desktop theme.

        for backup in source.glob("gtk-3.0/theme-assets/*~"):
            backup.unlink()

    for path in source.rglob("*"):
        if path.is_symlink() and (path.readlink().is_absolute() or
                                 not path.resolve().is_relative_to(source.resolve())):
            raise StudioError(f"Link leaves the theme: {path.name}")

    if target.parent.name == "themes":
        from gtk4_styles import LEGACY, prepare_legacy
        if target.name in LEGACY:
            prepare_legacy(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    source.rename(target)


class Library:
    def __init__(self, engine):
        """Initialize the archive reader and dependency resolver."""
        self.engine = engine
        self.catalog = read_json(HERE / "packs.json", None)
        if not self.catalog:
            raise StudioError(f"Missing RTD theme catalog in {HERE}")

    def unpack(self, filename, dest):
        """Unpack the selected family into staging."""
        return extract(ROOT / "payload" / filename, self.catalog["archives"][filename], dest)

    def prepare(self, values):
        """Install missing GTK, Shell and icon components for an OS look."""
        inventory = self.engine.installed()
        # A saved look can also reference components provided by a bundled pack.

        for kind, folder, marker in (("gtk", "themes", "gtk-3.0/gtk.css"),
                                      ("shell", "themes", "gnome-shell/gnome-shell.css"),
                                      ("icons", "icons", "index.theme")):
            name = values.get(kind)
            catalog = self.catalog["gtk" if kind == "shell" else kind]
            if not name or name in inventory[kind]:
                continue
            # The installer prefixes icon registrations when a name is taken.
            source_name = name.removeprefix('RTD-') if kind == 'icons' and name not in catalog else name
            if source_name not in catalog:
                continue
            if kind == "shell" and name == values.get("gtk"):
                continue  # Both components are in the same deployed directory.
            filename, member = catalog[source_name]
            self.engine.data.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=self.engine.data) as tmp:
                source = self.unpack(filename, Path(tmp)) / member
                target = self.engine.safe(self.engine.data / folder / name)
                deploy(source, target, marker)

    def install_plasma(self, shared=None):
        """Copy validated Plasma resources, never apply a layout from a vendor script."""
        data = shared or self.engine.data
        data.mkdir(parents=True, exist_ok=True)

        for filename in self.catalog["plasma"]:
            with tempfile.TemporaryDirectory(dir=data) as tmp:
                base = extract(ROOT / 'payload' / filename, self.catalog['archives'][filename],
                               Path(tmp), install=shared is None)

                for part, parent, marker in (
                    ("icons", "icons", "index.theme"),
                    ("desktoptheme", "plasma/desktoptheme", "metadata.json"),
                    ("window-decorations", "aurorae/themes", "metadata.desktop"),
                    ("look-and-feel", "plasma/look-and-feel", "metadata.json"),
                    ("plasma/desktoptheme", "plasma/desktoptheme", "metadata.json"),
                    ("plasma/look-and-feel", "plasma/look-and-feel", "metadata.json"),
                    ("aurorae", "aurorae/themes", "metadata.desktop"),
                    ("Kvantum", "Kvantum", None),
                    ("wallpaper", "wallpapers", "metadata.json"),
                ):

                    for item in (base / part).glob("*"):
                        if not item.is_dir():
                            continue
                        if part == 'plasma/desktoptheme':
                            # WhiteSur shares its panel icons between three variants.
                            if item.name in ('icons', 'icons-color'):
                                continue
                            shutil.copytree(base / part / 'icons', item / 'icons', symlinks=True)
                        target = data / parent / item.name
                        if not shared:
                            self.engine.safe(target)
                        deploy(item, target, marker or item.name + '.kvconfig')

                for pattern in ('color-schemes/*.colors', 'wallpapers/*.jpg'):

                    for item in base.glob(pattern):
                        target = data / item.parent.name / item.name
                        if not shared:
                            self.engine.safe(target)
                        if not os.path.lexists(target):
                            publish_file(item, target)

        return "Installed RTD Plasma themes. Choose a look in Global Theme."


def publish_file(source, target, *, mode=0o644):
    """Atomically add a verified asset; do not overwrite local files or follow links."""
    if source.is_symlink() or not source.is_file():
        raise StudioError(f'Invalid shared asset: {source.name}')
    if os.path.lexists(target):
        if target.is_symlink() or not target.is_file() or file_digest(target) != file_digest(source):
            raise StudioError(f'Local file conflicts with RTD: {target}. Back it up and retry.')
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        candidate = Path(tmp) / 'new'
        shutil.copyfile(source, candidate)
        candidate.chmod(mode)
        os.link(candidate, target)


def install_shared_gtk(destination):
    """Prepare each local pack once and use the same validated deployment as Customize."""
    destination.mkdir(parents=True, exist_ok=True)
    library = Library(None)
    by_archive = {}

    for name, (filename, member) in library.catalog['gtk'].items():
        target = destination / name
        if not (target / 'gtk-3.0/gtk.css').is_file():
            by_archive.setdefault(filename, []).append((target, member))

    for filename, members in by_archive.items():
        with tempfile.TemporaryDirectory(dir=destination) as tmp:
            pack = extract(ROOT / "payload" / filename, library.catalog['archives'][filename], Path(tmp), install=False)

            for target, member in members:
                deploy(pack / member, target, 'gtk-3.0/gtk.css')


def install_gallery_assets(action, share):
    """An installed Studio already owns the registrations. Never write behind its receipt."""
    if (ROOT / 'assets/receipt.json').is_file():
        print('Using registered Theme Studio Plus! assets. Use --install to update them.')
        return
    if action == 'icons':
        # The full installer is only shipped in source checkouts.
        sys.path.insert(0, str(ROOT / 'modules/installer'))
        from install import extract_icons
        icons = share / 'icons'
        icons.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=icons) as tmp:
            stage = Path(tmp) / 'icons'
            names = extract_icons(ROOT, stage)

            for name in names:
                dest = icons / name
                if not os.path.lexists(dest):
                    (stage / name).rename(dest)
                elif not (dest / 'index.theme').is_file():
                    raise StudioError(f'Incomplete existing icon theme: {dest}')

        return

    from wallpaper_catalog import wallpaper_xml
    from wallpapers import display_size, renderer
    images = renderer.catalog(ROOT)['images']
    directory = share / 'backgrounds/RTD'
    catalog = share / 'gnome-background-properties/rtd-themes.xml'
    with tempfile.TemporaryDirectory(dir=share) as tmp:
        folder = Path(tmp) / 'wallpaper'
        outputs = {key: folder / Path(key).name for key in images if key.startswith('RTD/')}
        renderer.prepare(ROOT, images, display_size(), outputs)
        files = sorted(outputs.values())
        paths = [directory / p.name for p in files]
        staged = Path(tmp) / catalog.name
        staged.write_text(wallpaper_xml(paths, catalog.parent))

        for source, target in zip(files, paths):
            publish_file(source, target)
            link = share / 'wallpapers' / target.name
            link.parent.mkdir(parents=True, exist_ok=True)
            if not os.path.lexists(link):
                link.symlink_to(target)

        publish_file(staged, catalog)


def install_shared(action):
    """Keep legacy OEM switches narrow; use the same verified readers as Studio."""
    share = Path('/usr/share')
    if action == 'gtk':
        install_shared_gtk(share / 'themes')
    elif action == 'kde':
        Library(None).install_plasma(shared=share)
    elif action in ('icons', 'wallpaper'):
        install_gallery_assets(action, share)
    elif action in ('fonts', 'starship'):
        import terminal_assets
        if action == 'fonts':
            terminal_assets.install_shared_fonts(Path('/usr/local/share/fonts/NerdFonts'))
        else:
            terminal_assets.install_shared_starship(Path('/usr/local/bin'))
    else:
        raise ValueError(f'Unknown shared asset: {action}')


if __name__ == '__main__':
    if len(sys.argv) < 2 or os.geteuid() != 0:
        sys.exit('Use plus-themes.sh --help for shared theme assets.')
    # Helpers import this module too; keep exception types identical in CLI mode.
    sys.modules['theme_archives'] = sys.modules[__name__]
    os.umask(0o022)
    try:

        for action in sys.argv[1:]:
            print(f'Preparing RTD {action}…', flush=True)
            try:
                install_shared(action)
            except MissingReader:
                import install_support
                install_support.install_reader(ask=True)
                install_shared(action)

    except (OSError, ValueError, StudioError, requirements.Cancelled) as error:
        sys.exit(f'RTD Themes: {error}')
