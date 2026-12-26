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
ROOT = BASE if (BASE / "packs.json").is_file() else BASE / "themes"
# Reuse the non-GTK settings engine. Never import Studio's GTK4 UI into GTK3.
sys.path.insert(0, str(HERE.parent / "Theme-Studio"))
from studio import Studio, StudioError, atomic_json, read_json

FIELDS = {"gtk": "Applications", "icons": "Icons", "cursor": "Pointer",
          "shell": "Shell", "mode": "Color mode", "wallpaper": "Wallpaper"}


def extract(archive, expected, dest):
    """Expand verified data in private staging, never run archive install scripts."""
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
        raise StudioError(f"Unexpected contents in {archive.name}. Repair RTD before applying.")
    if shutil.which("bsdtar"):
        subprocess.run(["bsdtar", "-xf", str(archive), "-C", str(dest)], check=True)
    else:
        try:
            import gi
            gi.require_version("GnomeAutoar", "0.1")
            from gi.repository import Gio, GnomeAutoar
        except (ImportError, ValueError):
            raise StudioError("Install bsdtar (libarchive-tools on Debian/Ubuntu) or GnomeAutoar to use bundled packs.")
        errors = []
        job = GnomeAutoar.Extractor.new(Gio.File.new_for_path(str(archive)),
                                       Gio.File.new_for_path(str(dest)))
        job.connect("error", lambda _, error: errors.append(str(error)))
        job.start()
        if errors:
            raise StudioError(errors[0])
    return dest / archive.stem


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
    target.parent.mkdir(parents=True, exist_ok=True)
    source.rename(target)


class Library:
    def __init__(self):
        self.engine = Studio()
        self.engine.state = self.engine.state.with_name("rtd-theme-manager")
        self.custom = self.engine.safe(self.engine.data / "rtd-theme-manager/packs")
        self.catalog = read_json(ROOT / "packs.json", None)
        if not self.catalog:
            raise StudioError(f"Missing RTD theme catalog in {ROOT}")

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
        inventory = self.engine.installed()
        # A saved look can also reference components provided by a bundled pack.
        for kind, folder, marker in (("gtk", "themes", "gtk-3.0/gtk.css"),
                                      ("icons", "icons", "index.theme")):
            name = values.get(kind)
            if not name or name in inventory[kind] or name not in self.catalog[kind]:
                continue
            filename, member = self.catalog[kind][name]
            self.engine.data.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=self.engine.data) as tmp:
                source = self.unpack(filename, Path(tmp)) / member
                target = self.engine.safe(self.engine.data / folder / name)
                deploy(source, target, marker)
        return self.engine.apply(**values)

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


def main():
    parser = argparse.ArgumentParser(description="Local RTD Plus themes")
    action = parser.add_mutually_exclusive_group(required=True)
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
    except (StudioError, OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
