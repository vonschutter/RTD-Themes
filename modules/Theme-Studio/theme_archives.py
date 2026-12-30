"""Verify local RTD theme archives for standalone and managed installations.

Run rtd-theme-studio apply-plus jazz --tint or apply-os win10-light as the
desktop user. Missing packs are staged locally, including RTD-prefixed icon
names when a third-party set occupies the usual location. Requires Python 3
and an archive reader; approved dependency repair may need elevation.
Use --noninteractive before the command to avoid interactive prompts.
The administrator's plus-themes.sh --gtk operation installs verified shared
GTK assets only, without invoking third-party setup scripts or setting a look.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from presets import HERE, ROOT
from studio import StudioError, read_json, file_digest
import theme_requirements as requirements


def autoar(archive, dest):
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
        self.engine = engine
        self.catalog = read_json(HERE / "packs.json", None)
        if not self.catalog:
            raise StudioError(f"Missing RTD theme catalog in {HERE}")

    def unpack(self, filename, dest):
        return extract(ROOT / filename, self.catalog["archives"][filename], dest)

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

    def install_plasma(self):
        data = self.engine.data
        data.mkdir(parents=True, exist_ok=True)
        for filename in self.catalog["plasma"]:
            with tempfile.TemporaryDirectory(dir=data) as tmp:
                base = self.unpack(filename, Path(tmp))
                for part, parent, marker in (
                    ("icons", "icons", "index.theme"),
                    ("desktoptheme", "plasma/desktoptheme", "metadata.json"),
                    ("window-decorations", "aurorae/themes", "metadata.desktop"),
                    ("look-and-feel", "plasma/look-and-feel", "metadata.json"),
                ):
                    for item in (base / part).glob("*"):
                        if item.is_dir():
                            deploy(item, self.engine.safe(data / parent / item.name), marker)
        return "Installed RTD Plasma themes for this account. Choose a look in Global Theme."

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
            pack = extract(ROOT / filename, library.catalog['archives'][filename], Path(tmp), install=False)
            for target, member in members:
                deploy(pack / member, target, 'gtk-3.0/gtk.css')


if __name__ == '__main__':
    if sys.argv[1:] != ['--gtk'] or os.geteuid() != 0:
        sys.exit('Use plus-themes.sh --gtk for shared theme assets.')
    os.umask(0o022)
    try:
        install_shared_gtk(Path('/usr/share/themes'))
    except (OSError, ValueError, StudioError) as error:
        sys.exit(f'RTD GTK themes: {error}')
