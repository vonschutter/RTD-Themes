"""Offline Plus packs. Only the shipped catalog may select archives for extraction."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ROOT = BASE if (BASE / "plus-themes.sh").is_file() else BASE / "themes"
# Reuse the non-GTK settings engine. Never import Studio's GTK4 UI into GTK3.
if str(HERE.parent / "Theme-Studio") not in sys.path:
    sys.path.insert(0, str(HERE.parent / "Theme-Studio"))
from studio import Studio, StudioError, atomic_json, read_json
import theme_requirements as requirements

FIELDS = {"gtk": "Applications", "icons": "Icons", "cursor": "Pointer",
          "shell": "Shell", "layout": "Layout", "mode": "Color mode", "wallpaper": "Wallpaper"}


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
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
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
    if not (source / marker).is_file():
        raise StudioError(f"Missing theme component: {source.name}/{marker}")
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
    def __init__(self, engine=None):
        self.engine = engine or Studio()
        if engine is None:
            self.engine.state = self.engine.state.with_name("rtd-theme-manager")
        self.custom = self.engine.safe(self.engine.data / "rtd-theme-manager/packs")
        self.catalog = read_json(HERE.parent / "Theme-Studio" / "packs.json", None)
        if not self.catalog:
            raise StudioError(f"Missing RTD theme catalog in {HERE.parent / 'Theme-Studio'}")

    def packs(self):
        for key, pack in self.catalog["packs"].items():
            yield key, dict(pack, wallpaper=str(ROOT / "wallpaper" / pack["wallpaper"]))
        for path in sorted(self.custom.glob("*.json")):
            if path.stem in self.catalog["packs"] or not re.fullmatch("[a-z0-9-]{1,64}", path.stem):
                continue
            try:
                pack = read_json(path, None)
                if (isinstance(pack, dict) and isinstance(pack.get("name"), str)
                        and set(pack) <= set(FIELDS) | {"name"} and len(pack) > 1
                        and all(isinstance(v, str) for v in pack.values())):
                    yield path.stem, pack
                else:
                    raise StudioError("Invalid theme fields")
            except (OSError, StudioError, ValueError) as error:
                print(f"Skipping {path.name}: {error}", file=sys.stderr)

    def save(self, name, values):
        name = name.strip()
        key = re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")
        if not key or len(key) > 64 or not values:
            raise StudioError("Choose components and a short name containing letters or numbers.")
        with self.engine.lock():
            path = self.custom / (key + ".json")
            if key in self.catalog["packs"] or path.exists():
                raise StudioError("That theme name is already in use.")
            atomic_json(path, dict(values, name=name))
        return key

    def unpack(self, filename, dest):
        return extract(ROOT / filename, self.catalog["archives"][filename], dest)

    def apply(self, key, only=None):
        pack = dict(self.packs()).get(key)
        if not pack:
            raise StudioError(f"Unknown theme: {key}")
        values = {k: pack[k] for k in FIELDS if k in pack and (only is None or k in only)}
        if not values:
            raise StudioError("Select at least one component.")
        if "wallpaper" in values and not Path(values["wallpaper"]).is_file():
            raise StudioError("Wallpaper not found: " + values["wallpaper"])
        self.prepare(values)
        complete = "gtk" in values and set(values) == set(pack).intersection(FIELDS)
        return self.engine.apply(complete=complete, **values)

    def prepare(self, values):
        """Share verified archive deployment, not Manager history, with Studio."""
        inventory = self.engine.installed()
        # A saved look can also reference components provided by a bundled pack.
        for kind, folder, marker in (("gtk", "themes", "gtk-3.0/gtk.css"),
                                      ("shell", "themes", "gnome-shell/gnome-shell.css"),
                                      ("icons", "icons", "index.theme")):
            name = values.get(kind)
            catalog = self.catalog["gtk" if kind == "shell" else kind]
            if not name or name in inventory[kind] or name not in catalog:
                continue
            if kind == "shell" and name == values.get("gtk"):
                continue  # Both components are in the same deployed directory.
            filename, member = catalog[name]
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


def profile_extensions(engine, profile, previous=None):
    """Prepare schema search paths before Core; restore unrelated UUIDs afterwards."""
    import gnome_extensions as extensions
    from gi.repository import GLib

    if profile == "distro-reset":
        print(engine.reset())
        return
    engine.safe(engine.data / "gnome-shell/extensions")
    requested = extensions.profile_dependencies(engine.data, profile)
    if previous is None:
        # Core configures both schemas, even when only one layout will be active.
        paths = extensions.ensure(engine.data, dict.fromkeys([*requested, extensions.PANEL, extensions.DOCK]))
        print(os.pathsep.join(str(p / "schemas") for p in paths.values() if (p / "schemas/gschemas.compiled").is_file()))
        return
    enabled = GLib.Variant.parse(None, previous, None, None).unpack()
    for change in extensions.activation(engine.settings, requested, enabled):
        engine.settings.set(*change)
    notice = extensions.status(requested)
    if notice:
        print(notice, file=sys.stderr)
    interface = engine.settings.setting("org.gnome.desktop.interface")
    gtk, icons = interface.get_string("gtk-theme"), interface.get_string("icon-theme")
    inventory = engine.installed()
    if gtk not in inventory["gtk"]:
        raise StudioError(f"Profile application theme is missing: {gtk}")
    if icons not in inventory["icons"]:
        raise StudioError(f"Profile icon theme is missing: {icons}")
    # Core controls the desktop profile; use the same CSS and icon handling as Plus!
    engine.state = engine.state.with_name("rtd-desktop-profiles")
    from desktop import ensure_overview
    print(engine.apply(gtk=gtk, icons=icons))
    ensure_overview(engine.settings)


def main():
    parser = argparse.ArgumentParser(description="Local RTD Plus themes")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--profile-schemas", help=argparse.SUPPRESS)
    action.add_argument("--finish-profile", nargs=2, help=argparse.SUPPRESS)
    parser.add_argument("--complete", action="store_true", help=argparse.SUPPRESS)
    action.add_argument("--apply", nargs=6, metavar=("GTK", "SHELL", "ICONS", "CURSOR", "COLOR", "WALLPAPER"))
    action.add_argument("--list-packs", action="store_true")
    action.add_argument("--apply-pack", metavar="ID")
    action.add_argument("--undo-pack", action="store_true")
    action.add_argument("--install-plasma", action="store_true")
    parser.add_argument("--only", choices=FIELDS, nargs="+")
    args = parser.parse_args()
    if args.only and not args.apply_pack:
        parser.error("--only requires --apply-pack")
    if os.geteuid() == 0 and not args.list_packs:
        parser.error("Use your desktop account, without sudo.")
    library = Library()
    if args.list_packs:
        for key, pack in library.packs():
            print(f"{key}\t{pack['name']}")
    elif args.profile_schemas:
        profile_extensions(library.engine, args.profile_schemas)
    elif args.finish_profile:
        profile_extensions(library.engine, *args.finish_profile)
    elif args.apply:
        values = {k: v for k, v in zip(("gtk", "shell", "icons", "cursor", "mode", "wallpaper"), args.apply)
                  if v != "__KEEP__"}
        if "mode" in values:
            values["mode"] = {"default": "light", "prefer-dark": "dark"}.get(values["mode"], values["mode"])
        print(library.engine.apply(complete=args.complete and "gtk" in values, **values))
    elif args.install_plasma:
        print(library.install_plasma())
    elif args.undo_pack:
        engine = library.engine
        engine.recover(undo=not (engine.state / "pending.json").exists())
        print("Previous appearance restored.")
    else:
        print(library.apply(args.apply_pack, args.only))


if __name__ == "__main__":
    try:
        main()
    except requirements.Cancelled as error:
        print(error, file=sys.stderr)
        sys.exit(125)
    except (StudioError, OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
