#!/usr/bin/env python3
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  studio.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Theme Studio Plus! user-local appearance engine and CLI.
#:: Value:        Apply a selected look with a recoverable record of prior settings.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio list os
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Theme Studio Plus! user-local appearance engine and CLI.

Run rtd-theme-studio list os as a desktop user to inspect available looks.
Use apply-plus jazz --tint-only for subtle window tinting, clear-plus-colors to
remove them or apply-plus jazz --tint --tint-shell for the full look.
Run rtd-theme-studio reset to set aside GTK 3/4 user styles and theme keys;
undo restores them. Only the current account changes; no elevation required.
Use install win11 --profile all-colors to prepare variants without applying them.
Full Plus! and OS looks include matching sounds unless --no-sounds is selected.
Use apply-look ember-dark for native GNOME mode, a tint and coordinated folders.
Use apply --gtk Adwaita or apply --shell Orchis-Dark to change one component
without selecting a different accent, color scheme or icon set.
Full Looks suspend prior GTK overrides inside the same Undo transaction.
Plus! and individual controls remain incremental.
Use live-files on to enable in-process updates for Files after one restart.
Other applications may need to reopen to reload user GTK4 styles.
Use apply-sounds nature --login, preview-sound nature, or reset-sounds.
Use slideshow --category Nature --minutes 15 to rotate wallpapers with GNOME;
list wallpapers shows installed choices. No timer service or elevation is needed.
Undo covers both appearance and audio. Login playback never installs software.
Use rtd-theme-studio oem-terminal on|off|status for the Desktop Tweaks preset.
Status is read-only. Changes use the terminal journal, not desktop Undo.
At GNOME login, rtd-theme-studio migrate-launchers repairs this user's old
Studio shortcuts, wallpaper URIs and panel artwork without installing software
or replacing Undo history. Saved looks and snapshots resolve moved media on read.
Requires Python 3.10+, the Studio modules and the selected desktop tools.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import uuid

import theme_requirements as requirements
import presets
from gtk4_styles import ACCENTS, COLORS

HERE = Path(__file__).resolve().parent
SOURCE_INDEX = HERE / 'sources.json'
INTERFACE = 'org.gnome.desktop.interface'
BACKGROUND = 'org.gnome.desktop.background'
PANEL_ICON = ('org.gnome.shell.extensions.dash-to-panel', 'show-apps-icon-file')
WALLPAPERS = ((BACKGROUND, 'picture-uri'), (BACKGROUND, 'picture-uri-dark'))
SHELL = 'org.gnome.shell.extensions.user-theme'
WM = 'org.gnome.desktop.wm.preferences'


# Compatibility for saved looks and rollback snapshots

def moved_media():
    """Map only packaged, still-present artwork from the previous managed layout."""
    wallpapers, icons = {}, {}
    if presets.ROOT.name == 'themes':
        old = presets.ROOT.parent / 'modules/Theme-Studio/Media_files'

        for item in presets.plus_themes() + presets.os_looks():
            path = Path(item['wallpaper'])
            if path.is_relative_to(presets.MEDIA) and path.is_file():
                wallpapers[old / path.relative_to(presets.MEDIA)] = path

        for mode in ('light', 'dark'):
            path = presets.MEDIA / f'start-{mode}.svg'
            if path.is_file():
                icons[quote(str(old / path.name))] = quote(str(path))

    uris = {quote(before.as_uri()): quote(after.as_uri()) for before, after in wallpapers.items()}
    return wallpapers, {**dict.fromkeys(WALLPAPERS, uris), PANEL_ICON: icons}


class StudioError(Exception):
    """An actionable error suitable for display in either frontend."""


def atomic_json(path, data):
    """Publish metadata by replacing the destination atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('x', encoding='utf-8') as stream:
            json.dump(data, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_json(path, default):
    """Read stored JSON with the supplied fallback."""
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError) as error:
        raise StudioError(f'Cannot read {path}: {error}; preserve this file for recovery.') from error


def run(argv, **kwargs):
    """Run an external desktop utility."""
    kwargs.setdefault('input', '')
    try:
        result = subprocess.run(argv, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=600, **kwargs)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise StudioError(f'{argv[0]} could not finish: {error}') from error
    if result.returncode:
        output = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', result.stdout)
        raise StudioError(f'{argv[0]} failed:\n{output[-5000:]}')
    return result.stdout


def catalog():
    """Load appearance choices from the catalog."""
    return read_json(HERE / 'catalog.json', [])


def file_digest(path):
    """Hash large theme and font packs without a second copy in memory."""
    digest = hashlib.sha256()
    with path.open('rb') as stream:

        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)

    return digest.hexdigest()


def asset_cache(kind):
    """Locate the user asset cache."""
    root = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache')
    return root / 'rtd-theme-studio' / kind


def cache_copy(source, target):
    """An unavailable cache must not invalidate an otherwise good installation."""
    try:
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            candidate = Path(tmp) / 'asset'
            shutil.copyfile(source, candidate)
            candidate.replace(target)
        return True
    except OSError:
        return False


# Catalog sources and bounded extraction

def family_source(entry, stage):
    """Use only the exact pinned revision. Never extract a corrupt local mirror."""
    directory = 'gtk' if entry['kind'] == 'theme' else 'icon'
    local = presets.ROOT / 'payload' / directory / (entry['id'] + '.tar.xz')
    index = read_json(SOURCE_INDEX, {})
    record = index.get(entry['id'], {})
    digest = hashlib.sha256()
    if local.is_file() and all(record.get(k) == entry[k] for k in ('repository', 'revision')):
        checksum = file_digest(local)
        if checksum != record.get('sha256'):
            raise StudioError(f'Checksum mismatch for {local.name}. Repair RTD or restore the archive and retry.')
        return local, checksum

    # Cache only the fallback download, not a second copy of shipped archives.
    # This digest detects damaged cache entries, not publisher identity.
    identity = hashlib.sha256(f"{entry['repository']}@{entry['revision']}".encode()).hexdigest()
    cached = asset_cache(directory) / (identity + '.tar.gz')
    receipt = cached.with_suffix('.sha256')
    if cached.is_file() and receipt.is_file() and not (cached.is_symlink() or receipt.is_symlink()):
        if cached.stat().st_size <= 250 * 1024**2 and receipt.stat().st_size == 64:
            checksum = file_digest(cached)
            if checksum == receipt.read_text(encoding='ascii', errors='replace'):
                return cached, checksum

    # Older/minimal installations and newly pinned families may lack a mirror.
    archive = stage / 'source.tar.gz'
    url = f"https://codeload.github.com/{entry['repository']}/tar.gz/{entry['revision']}"
    try:
        with urllib.request.urlopen(url, timeout=45) as response, archive.open('wb') as output:
            total = 0

            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > 250 * 1024 * 1024:
                    raise StudioError('Download exceeds 250 MiB limit.')
                digest.update(chunk)
                output.write(chunk)

    except OSError as error:
        raise StudioError(f'Download failed: {error}. Restore the bundled archive or retry online.') from error
    if cache_copy(archive, cached):
        digest_file = stage / 'source.sha256'
        digest_file.write_text(digest.hexdigest())
        cache_copy(digest_file, receipt)
    return archive, digest.hexdigest()


def looks():
    """Thirty original coordinated presets using pinned community theme families."""
    names = ['Aurora', 'Graphite', 'Lagoon', 'Ember', 'Orchid', 'Forest', 'Rose',
             'Nord', 'Sunrise', 'Cobalt', 'Moss', 'Plum', 'Copper', 'Ocean', 'Slate']
    accents = [0, 8, 1, 4, 7, 2, 6, 0, 3, 0, 2, 7, 4, 1, 8]
    themes = [entry['id'] for entry in catalog() if entry['kind'] == 'theme']
    themes[5] = 'catppuccin'
    icon_pairs = [('tela', 'tela-circle'), ('whitesur-icons', 'whitesur-icons'),
                  ('colloid-icons', 'colloid-icons'), ('papirus', 'papirus'),
                  ('fluent-icons', 'fluent-icons'), ('papirus', 'papirus'),
                  ('qogir-icons', 'qogir-icons'), ('numix-circle', 'numix-circle'),
                  ('mcmojave-circle', 'mcmojave-circle'), ('zafiro', 'zafiro'),
                  ('candy', 'candy'), ('tela', 'tela'), ('reversal', 'reversal'),
                  ('la-capitaine', 'la-capitaine'), ('numix', 'numix')]
    return [dict(id=f'{name.lower()}-{mode}', name=f'{name} {mode.title()}',
                 theme_family=themes[index], icon_family=icon_pairs[index][mode == 'dark'],
                 mode=mode, accent=ACCENTS[accents[index]], color=COLORS[accents[index]],
                 style=index, gtk='Adwaita-dark' if mode == 'dark' else 'Adwaita',
                 icons='Adwaita', shell='')
            for index, name in enumerate(names) for mode in ('light', 'dark')]


def extract_archive(archive, destination, exclude_top=(), link_prefixes=None):
    """Extract bounded regular files/directories, then safe internal symlinks only."""
    with tarfile.open(archive) as source:
        members = [m for m in source.getmembers()
                   if not (len(PurePosixPath(m.name).parts) > 1 and PurePosixPath(m.name).parts[1].lower() in exclude_top)]
        if len(members) > 150000 or sum(m.size for m in members) > 1500 * 1024 * 1024:
            raise StudioError('Archive exceeds the extraction limit.')
        links = []

        for member in members:
            name = PurePosixPath(member.name)
            if name.is_absolute() or '..' in name.parts:
                raise StudioError('Unsafe path in theme archive.')
            target = destination.joinpath(*name.parts)
            if not target.resolve().is_relative_to(destination.resolve()):
                raise StudioError('Archive path leaves its destination.')
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.extractfile(member) as reader, target.open('xb') as writer:
                    shutil.copyfileobj(reader, writer)
                target.chmod(0o755 if member.mode & 0o111 else 0o644)
            elif member.issym():
                links.append((target, member.linkname))
            else:
                raise StudioError('Archive contains a device, hard link, or unsupported entry.')

        for target, link in links:

            for prefix, relative in (link_prefixes or {}).items():
                if link.startswith(prefix):
                    root_name = target.relative_to(destination).parts[0]
                    fixed = destination / root_name / relative / link[len(prefix):]
                    link = os.path.relpath(fixed, target.parent)
                    break

            if Path(link).is_absolute() or not (target.parent / link).resolve().is_relative_to(destination.resolve()):
                raise StudioError('Unsafe symbolic link in theme archive.')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(link)

        for target, _ in links:
            try:
                if not target.resolve().is_relative_to(destination.resolve()):
                    raise StudioError('Symbolic link chain leaves the archive.')
            except RuntimeError as error:
                raise StudioError('Cyclic symbolic link in archive.') from error


def copy_assets(source, destination, boundary, kind, sibling_roots=None):
    """Materialize valid internal links with cycle/size checks, omitting dead links."""
    runtime = {'gtk-2.0', 'gtk-3.0', 'gtk-4.0', 'gnome-shell', 'cinnamon', 'metacity-1',
               'xfwm4', 'unity', 'assets', 'index.theme', 'plank'}
    count = total = skipped = 0
    boundary_root = boundary.resolve()
    source_root = source.resolve()
    link_roots = {source_root: destination, **(sibling_roots or {})}

    def copy(item, target, ancestors, depth=0):
        """Copy the selected asset into place."""
        nonlocal count, total, skipped
        try:
            resolved = item.resolve()
        except RuntimeError as error:
            raise StudioError('Cyclic asset link.') from error
        if not resolved.is_relative_to(boundary_root):
            raise StudioError(f'External asset link: {item.name}')
        if item.is_symlink() and not item.exists():
            skipped += 1
            return
        if item.is_symlink() and kind == 'icons':
            if item.is_dir() and resolved in ancestors:
                raise StudioError('Cyclic asset directory link.')

            for original, installed in link_roots.items():
                if resolved.is_relative_to(original):
                    mapped = installed / resolved.relative_to(original)
                    target.symlink_to(os.path.relpath(mapped, target.parent))
                    return

        count += 1
        if count > 150000 or depth > 50:
            raise StudioError('Asset tree exceeds safety limits.')
        if item.is_dir():
            if resolved in ancestors:
                raise StudioError('Cyclic asset directory link.')
            target.mkdir()

            for child in sorted(item.iterdir()):
                if depth == 0 and kind == 'theme' and child.name not in runtime and not re.match(r'(licen[sc]e|copying|notice)', child.name, re.I):
                    continue
                copy(child, target / child.name, ancestors | {resolved}, depth + 1)

        elif item.is_file():
            total += item.stat().st_size
            if total > 1500 * 1024 * 1024:
                raise StudioError('Expanded assets exceed 1.5 GiB.')
            shutil.copyfile(item, target)
            target.chmod(0o644)
        else:
            raise StudioError('Asset is not a regular file or directory.')

    copy(source, destination, set())
    return skipped


def normalize_build_links(output, source):
    """Translate absolute paths emitted inside the sandbox to staged relative links."""

    for path in output.rglob('*'):
        if not path.is_symlink():
            continue
        link = os.readlink(path)

        for prefix, directory in (('/output/', output), ('/source/', source)):
            if link.startswith(prefix):
                target = directory / link[len(prefix):]
                if not target.resolve().is_relative_to(directory.resolve()):
                    raise StudioError('Build link leaves its staged directory.')
                path.unlink()
                path.symlink_to(os.path.relpath(target, path.parent))
                break


# Desktop settings backend

class Settings:
    def __init__(self):
        """Initialize the desktop settings adapter."""
        try:
            from gi.repository import Gio, GLib
        except ImportError as error:
            raise StudioError('Install Python GObject bindings to manage GNOME settings.') from error
        self.Gio, self.GLib = Gio, GLib
        self.source = Gio.SettingsSchemaSource.get_default()
        self.cache = {}
        self.load_shell_schema()

    def load_shell_schema(self):
        """Locate the User Themes settings schema."""
        from gnome_extensions import SCHEMAS, roots
        data = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share'))
        self.source = self.Gio.SettingsSchemaSource.get_default()

        for uuid, (schema, _) in SCHEMAS.items():
            self.cache.pop(schema, None)

            for root in roots(data):
                extension = root / uuid
                if not (extension / 'metadata.json').is_file():
                    continue
                schemas = extension / 'schemas'
                if (schemas / 'gschemas.compiled').is_file():
                    try:
                        self.source = self.Gio.SettingsSchemaSource.new_from_directory(str(schemas), self.source, False)
                    except self.GLib.Error:
                        # Do not let one damaged extension stop Studio opening.
                        # Repair it on selection, before any appearance writes.
                        pass
                break

    def setting(self, schema):
        """Resolve a settings object for the requested schema."""
        if schema not in self.cache:
            definition = self.source.lookup(schema, True) if self.source else None
            if not definition:
                raise StudioError(f'Missing GNOME schema: {schema}. Shell themes need the User Themes extension installed and enabled.')
            self.cache[schema] = self.Gio.Settings.new_full(definition, None, None)
        return self.cache[schema]

    def has(self, schema, key):
        """Check whether the requested key is available."""
        try:
            return self.setting(schema).props.settings_schema.has_key(key)
        except StudioError:
            return False

    def get(self, schema, key):
        """Read the current desktop preference."""
        return self.setting(schema).get_value(key).print_(True)

    def check(self, schema, key, value):
        """Validate a value before changing the desktop."""
        settings = self.setting(schema)
        if not self.has(schema, key) or not settings.is_writable(key):
            raise StudioError(f'Setting is unavailable or locked: {schema} / {key}')
        definition = settings.props.settings_schema.get_key(key)
        try:
            parsed = self.GLib.Variant.parse(definition.get_value_type(), value, None, None)
        except self.GLib.Error as error:
            raise StudioError(f'Invalid value for {key}: {error}') from error
        if not definition.range_check(parsed):
            raise StudioError(f'Unsupported value for {key}: {value}')
        return parsed

    def set(self, schema, key, value):
        """Write a supported desktop preference."""
        parsed = self.check(schema, key, value)
        if not self.setting(schema).set_value(key, parsed):
            raise StudioError(f'Could not write {schema} / {key}')
        self.Gio.Settings.sync()
        if self.get(schema, key) != parsed.print_(True):
            raise StudioError(f'GNOME did not persist {key}; check the session D-Bus connection.')

    def default(self, schema, key):
        """Read the default for a desktop key."""
        return self.setting(schema).get_default_value(key).print_(True)


class Studio:
    """One user-scoped engine for GTK, command-line and OEM operations."""

    # Paths, locking and inventory
    def __init__(self, home=None, settings=None):
        """Initialize per-account paths and appearance state."""
        self.home = Path(home or Path.home()).resolve()
        self.data = self._xdg('XDG_DATA_HOME', '.local/share')
        self.config = self._xdg('XDG_CONFIG_HOME', '.config')
        self.state = self._xdg('XDG_STATE_HOME', '.local/state') / 'rtd-theme-studio'
        self.assets = self.data / 'rtd-theme-studio'
        self.settings_backend = settings

    def _xdg(self, variable, fallback):
        """Resolve a user directory with its XDG fallback."""
        path = Path(os.environ.get(variable, str(self.home / fallback)))
        if not path.is_absolute() or not path.resolve().is_relative_to(self.home):
            raise StudioError(f'{variable} must be an absolute directory inside your home.')
        return path

    @property
    def settings(self):
        """Access the active desktop settings adapter."""
        if self.settings_backend is None:
            self.settings_backend = Settings()
        return self.settings_backend

    def safe(self, path):
        """Check that a destination belongs to the managed area."""
        if not path.resolve().is_relative_to(self.home):
            raise StudioError(f'Refusing to modify a path outside your home: {path}')
        return path

    @contextlib.contextmanager
    def lock(self):
        """Serialize changes to the user’s appearance state."""
        self.safe(self.state).mkdir(parents=True, exist_ok=True)
        with (self.state / 'lock').open('a') as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise StudioError('Another Theme Studio Plus! operation is running.') from error
            yield

    def registry(self):
        """Read the registry of installed assets."""
        registry = read_json(self.state / 'installed.json', {})
        if not isinstance(registry, dict) or any(
            not isinstance(key, str) or not isinstance(entry, dict)
            or not isinstance(entry.get('paths'), list)
            or not all(isinstance(path, str) for path in entry['paths'])
            for key, entry in registry.items()
        ):
            raise StudioError('Invalid installed-family manifest. Preserve installed.json for recovery.')
        return registry

    def installed(self):
        """List installed appearance choices."""
        result = {key: {} for key in ('gtk', 'shell', 'icons', 'cursor')}
        roots = [self.data, self.home / '.local/share', Path('/usr/local/share'), Path('/usr/share')]
        theme_roots = [self.home / '.themes'] + [root / 'themes' for root in roots]
        icon_roots = [self.home / '.icons'] + [root / 'icons' for root in roots]

        for root in reversed(theme_roots):
            if root.is_dir():

                for path in sorted(root.iterdir()):
                    if (path / 'gtk-3.0/gtk.css').is_file() or (path / 'gtk-4.0/gtk.css').is_file():
                        result['gtk'][path.name] = str(path)

        from gnome_extensions import shell_inventory
        result['shell'] = shell_inventory(self.home, self.data)

        for root in reversed(icon_roots):
            if root.is_dir():

                for path in sorted(root.iterdir()):
                    if (path / 'index.theme').is_file():
                        result['icons'][path.name] = str(path)
                    if (path / 'cursors').is_dir():
                        result['cursor'][path.name] = str(path)

        # GTK's built-in Adwaita styles do not require external CSS files.
        result['gtk'].setdefault('Adwaita', '')
        result['gtk'].setdefault('Adwaita-dark', '')
        return result

    def wallpaper(self, look):
        """Resolve the picture for a selected look."""
        path = self.safe(self.assets / 'wallpapers' / (look['id'] + '.svg'))
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            bg = '#121822' if look['mode'] == 'dark' else '#edf2f7'
            offset = 200 + look['style'] * 130
            path.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 3840 2160">
<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="{bg}"/><stop offset="1" stop-color="{look['color']}"/></linearGradient><radialGradient id="h"><stop stop-color="{look['color']}" stop-opacity=".8"/><stop offset="1" stop-color="{bg}" stop-opacity="0"/></radialGradient></defs>
<rect width="3840" height="2160" fill="url(#g)"/><ellipse cx="{offset}" cy="500" rx="1900" ry="1400" fill="url(#h)"/><path d="M0 1700 Q{offset} 700 3840 1500 V2160 H0Z" fill="{bg}" opacity=".45"/><path d="M0 1950 Q2400 {offset} 3840 1800 V2160 H0Z" fill="{bg}" opacity=".35"/></svg>''')
        return path

    # Family installation, isolated builds and removal

    def install(self, family_id, profile="default", *, reinstall=False):
        """Install the chosen family into user storage."""
        if os.geteuid() == 0:
            raise StudioError('Refusing to install a per-user theme with administrator privileges.')
        entry = next((e for e in catalog() if e['id'] == family_id), None)
        if not entry:
            raise StudioError('Unknown family.')
        if profile not in entry.get('profiles', {'default': []}):
            raise StudioError('Unsupported build profile for this family.')
        if entry['method'] == 'bundled' and family_id == 'win11':
            with self.lock():
                pack = presets.win11_base(self)
                name, _ = pack
                if profile == 'all-colors':
                    palettes = presets.plus_themes()

                    for item in palettes:
                        presets.palette_icons(self, item, pack=pack)

                    return f'Prepared {len(palettes)} folder palettes sharing {name}. Select one in Customize.'
                return f'{name} is ready. Select it in Customize or use Plus! to tint folders.'
        if not entry.get('revision'):
            raise StudioError('Missing pinned source revision.')
        with self.lock():
            registry = self.registry()
            if family_id in registry and not reinstall:
                existing = registry[family_id].get('profile', 'default')
                if existing != profile and profile != 'default':
                    raise StudioError(f'Family already installed with profile {existing}; reset and remove it before choosing another profile.')
                if not all(Path(p).exists() for p in registry[family_id]['paths']):
                    raise StudioError('Managed files are missing. Remove this family and install it again to repair it.')
                return f"Already installed: {entry['name']} ({existing})"
            self.safe(self.assets).mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='build-', dir=self.assets) as directory:
                stage = Path(directory)
                archive, digest = family_source(entry, stage)
                source = stage / 'source'
                source.mkdir()
                extract_archive(archive, source, exclude_top=('icons',) if entry['kind'] == 'theme' else (),
                                link_prefixes=entry.get('link_prefixes'))
                roots = list(source.iterdir())
                if len(roots) != 1 or not roots[0].is_dir():
                    raise StudioError('Source archive does not have one root directory.')
                root = roots[0]
                output = stage / 'output'
                output.mkdir()
                if entry['method'] == 'installer':
                    self.build(root, output, entry, profile)
                    candidates = list(output.iterdir())
                else:
                    marker = 'gtk-3.0/gtk.css' if entry['kind'] == 'theme' else 'index.theme'
                    candidates = sorted({p.parent.parent if entry['kind'] == 'theme' else p.parent
                                         for p in root.rglob(marker)})
                candidates = [p for p in candidates if p.is_dir() and (
                    (p / 'gtk-3.0/gtk.css').exists() or (p / 'index.theme').exists())]
                if not candidates:
                    raise StudioError('This source has no ready-to-install assets. Build support is needed for this revision.')
                destination = self.safe(self.data / ('themes' if entry['kind'] == 'theme' else 'icons'))
                destination.mkdir(parents=True, exist_ok=True)
                previous = [Path(p) for p in registry.get(family_id, {}).get('paths', [])]

                for path in previous:
                    if path.parent != destination or path.name in ('.', '..') or path.is_symlink() or (
                            path.exists() and not path.is_dir()):
                        raise StudioError(f'Invalid managed directory: {path}')
                    self.safe(path)

                targets = []

                for candidate in candidates:
                    name = entry['name'].replace(' ', '-') if candidate == root else candidate.name
                    target = self.safe(destination / name)
                    if (target.exists() and target not in previous) or target.is_symlink() or target in targets:
                        raise StudioError(f'Will not overwrite an existing theme: {target}')
                    targets.append(target)

                sibling_roots = {candidate.resolve(): target for candidate, target in zip(candidates, targets)}

                for path in previous:
                    if path not in targets:
                        self.check_unused(path)

                copied = []
                backups = {}
                skipped = 0
                try:
                    # Move only receipt-owned directories; a failed rebuild
                    # must leave even a partially damaged installation usable.

                    for path in previous:
                        if path.exists():
                            backup = destination / ('.rtd-backup-' + uuid.uuid4().hex)
                            path.rename(backup)
                            backups[path] = backup

                    for candidate, target in zip(candidates, targets):
                        copied.append(target)
                        skipped += copy_assets(candidate, target, stage, entry['kind'], sibling_roots)

                    notice_dir = self.safe(self.assets / 'sources' / family_id)
                    notice_dir.mkdir(parents=True, exist_ok=True)

                    for item in root.iterdir():
                        if item.is_file() and re.match(r'(licen[sc]e|copying|notice|readme|authors|credits)', item.name, re.I):
                            shutil.copy2(item, notice_dir / item.name)

                    if family_id == 'tela-circle':
                        # Supply only the GPLv3 text, not the following LGPL supplement.
                        license_text = (presets.ROOT / 'LICENSE').read_bytes()
                        (notice_dir / 'GPL-3.txt').write_bytes(license_text.partition(b'\n---\n')[0])
                    registry[family_id] = dict(paths=[str(p) for p in targets], repository=entry['repository'],
                                               revision=entry['revision'], sha256=digest, profile=profile)
                    atomic_json(self.state / 'installed.json', registry)
                except Exception:

                    for target in copied:
                        if target.exists():
                            shutil.rmtree(target)

                    for path, backup in backups.items():
                        backup.rename(path)

                    raise

                for backup in backups.values():
                    shutil.rmtree(backup)

                message = f"Installed {len(targets)} variants of {entry['name']}. Select an installed variant to apply."
                if skipped:
                    message += f' Omitted {skipped} dangling upstream asset links; missing icons use theme inheritance.'
                return message

    def build(self, source, output, entry, profile="default"):
        """Prepare the files required by a catalog entry."""
        if os.geteuid() == 0:
            raise StudioError('Refusing to build a per-user theme with administrator privileges.')
        requirements.require('bwrap', *entry.get('requires', []))
        build_dir = entry.get('build_dir', '.')
        if not (source / build_dir / 'install.sh').is_file():
            raise StudioError('The pinned source has no supported install.sh.')
        # No user home, network, D-Bus, display, or writable system directories.
        args = ['bwrap', '--unshare-all', '--die-with-parent', '--new-session', '--cap-drop', 'ALL',
                '--clearenv', '--setenv', 'PATH', '/usr/bin:/bin', '--setenv', 'HOME', '/home/builder',
                '--setenv', 'LANG', 'C.UTF-8', '--setenv', 'TERM', 'dumb', '--setenv', 'BATCH_MODE', 'true',
                '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp',
                '--dir', '/home', '--dir', '/home/builder']

        for name in ('usr', 'bin', 'lib', 'lib64', 'etc'):
            path = Path('/') / name
            if path.exists():
                args += ['--ro-bind', str(path), str(path)]

        for command in ('sudo', 'pkexec', 'apt', 'apt-get', 'dnf', 'yum', 'pacman', 'zypper', 'swupd', 'xbps-install'):
            executable = Path('/usr/bin') / command
            if executable.exists():
                args += ['--ro-bind', '/usr/bin/false', str(executable.resolve())]

        args += ['--bind', str(source), '/source', '--bind', str(output), '/output', '--chdir', '/source' + ('/' + build_dir if build_dir != '.' else ''),
                 'bash', './install.sh']
        options = entry.get('profiles', {'default': []})[profile]
        # McMojave consumes the argument *after* its destination too.
        # Its boolean folder option must therefore come first.
        destination = ['-d', '/output']
        args += options + destination if entry['id'] == 'mcmojave-circle' else destination + options
        try:
            run(args)
            normalize_build_links(output, source)
        except StudioError as error:
            raise StudioError(
                'Isolated build failed; no desktop settings changed. The build ran '
                f'unprivileged as desktop UID {os.geteuid()}; /output is its temporary sandbox staging directory.\n{error}'
            ) from error

    def check_unused(self, path):
        """Reject removal of assets still in use."""

        for schema, key in ((INTERFACE, 'gtk-theme'), (INTERFACE, 'icon-theme'),
                            (INTERFACE, 'cursor-theme'), (SHELL, 'name')):
            if self.settings.has(schema, key) and self.settings.get(schema, key) == quote(path.name):
                raise StudioError('This family is active. Apply another look or reset before removing it.')

        if path.parent == self.data / 'icons' and self.settings.has(INTERFACE, 'icon-theme'):
            active = self.settings.get(INTERFACE, 'icon-theme').strip("'")
            if presets.inherited_icons(self, active) == path.name:
                raise StudioError('The current Look uses this icon family. Switch icons before removing it.')
        css = self.config / 'gtk-4.0/gtk.css'
        if css.is_file() and path.as_uri() in css.read_text():
            raise StudioError('GTK4 styling still uses this family. Reset styling before removal.')

    def uninstall(self, family_id):
        """Remove the selected managed assets."""
        with self.lock():
            registry = self.registry()
            if family_id not in registry:
                raise StudioError('Only families installed by Theme Studio Plus! can be removed.')
            paths = [Path(p) for p in registry[family_id]['paths']]

            for path in paths:
                if (path.parent not in (self.data / 'themes', self.data / 'icons') or path.name == '..'
                        or path.is_symlink() or (path.exists() and not path.is_dir())):
                    raise StudioError('Invalid managed asset path; refusing removal.')
                self.safe(path)
                self.check_unused(path)

            # A failed rename or registry write must not leave a half-removed family.
            retired = []
            with contextlib.ExitStack() as undo:

                for path in paths:
                    if path.exists():
                        backup = path.with_name('.rtd-remove-' + uuid.uuid4().hex)
                        path.rename(backup)
                        undo.callback(backup.rename, path)
                        retired.append(backup)

                del registry[family_id]
                atomic_json(self.state / 'installed.json', registry)
                undo.pop_all()

            for backup in retired:
                shutil.rmtree(backup)

            return 'Removed managed family.'

    # Undo journal and appearance transactions

    def snapshot(self, changes, include_gtk4=True, include_gtk3=False, layout=None, defaults=None, plus=None, login=None):
        """Capture settings and files needed for Undo."""
        folder = self.safe(self.state / 'history' / (time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8]))
        folder.mkdir(parents=True)
        settings = [[schema, key, self.settings.get(schema, key)] for schema, key, _ in changes]
        snapshot = {'settings': settings}
        if login is not None:
            from sound_themes import login_state
            snapshot['sound_login'] = login_state(self)
        if layout is not None:
            snapshot['layout'] = layout
        if plus:
            # Only the delimited block is ours. Undo must leave later edits to
            # the rest of gtk.css and the separate gtk-dark.css untouched.
            snapshot['plus'] = plus
        if defaults is not None:
            snapshot['defaults'] = True
            snapshot['created_styles'] = []

            for relative in defaults:
                original = self.config / relative
                if not original.is_symlink() and not original.exists():
                    snapshot['created_styles'].append(str(relative))
                    continue
                backup = folder / relative
                backup.parent.mkdir(exist_ok=True)
                shutil.copy2(original, backup, follow_symlinks=False)

        if include_gtk3:
            path = self.safe(self.config / 'gtk-3.0/gtk.css')
            snapshot['gtk3_exists'] = path.is_file()
            if path.is_file():
                shutil.copy2(path, folder / 'gtk3.css')
        if not include_gtk4:
            atomic_json(folder / 'snapshot.json', snapshot)
            return folder
        gtk = self.safe(self.config / 'gtk-4.0')
        if gtk.is_symlink():
            raise StudioError('GTK4 configuration directory is a symlink; move it to a real directory before applying styling.')
        if gtk.exists():
            backup = folder / 'gtk-4.0'
            backup.mkdir()

            for name in ('gtk.css', 'gtk-dark.css'):
                path = gtk / name
                if path.is_file() or path.is_symlink():
                    shutil.copy2(path, backup / name, follow_symlinks=False)

        atomic_json(folder / 'snapshot.json', dict(snapshot, gtk4_exists=gtk.exists()))
        return folder

    def restore_files(self, folder, snapshot):
        """Restore saved files after a failed or reversed change."""
        target = self.safe(self.config / 'gtk-4.0')
        if target.is_symlink():
            raise StudioError('GTK4 configuration became a symlink; refusing to replace it.')
        if snapshot['gtk4_exists']:
            target.mkdir(parents=True, exist_ok=True)

        for name in ('gtk.css', 'gtk-dark.css'):
            path = target / name
            backup = folder / 'gtk-4.0' / name
            path.unlink(missing_ok=True)
            if backup.is_file() or backup.is_symlink():
                shutil.copy2(backup, path, follow_symlinks=False)

        if not snapshot['gtk4_exists'] and target.exists() and not any(target.iterdir()):
            target.rmdir()

    def rollback(self, folder):
        """Reinstate the state saved before the operation."""
        snapshot = read_json(folder / 'snapshot.json', None)
        if not snapshot:
            raise StudioError('Snapshot is missing.')
        failures = []
        _, moves = moved_media()

        for schema, key, value in reversed(snapshot['settings']):
            try:
                self.settings.set(schema, key, moves.get((schema, key), {}).get(value, value))
            except StudioError as error:
                failures.append(str(error))

        if 'sound_login' in snapshot:
            from sound_themes import set_login
            set_login(self, snapshot['sound_login'])
        if 'plus' in snapshot:
            from gtk4_styles import highlight_css

            for version in ('gtk-3.0', 'gtk-4.0'):
                if version in snapshot['plus']:
                    path = self.safe(self.config / version / 'gtk.css')
                    highlight_css(path, snapshot['plus'][version])

        if snapshot.get('defaults'):
            self.restore_defaults(folder, snapshot.get('created_styles', ()))
        if 'gtk4_exists' in snapshot:
            self.restore_files(folder, snapshot)
        if 'gtk3_exists' in snapshot:
            path = self.safe(self.config / 'gtk-3.0/gtk.css')
            if path.is_symlink() or path.parent.is_symlink():
                raise StudioError('Refusing to overwrite linked GTK3 styles during recovery.')
            if snapshot['gtk3_exists']:
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(folder / 'gtk3.css', path)
            else:
                path.unlink(missing_ok=True)
        if 'layout' in snapshot:
            atomic_json(self.layout_file(), snapshot['layout'])
        if failures:
            raise StudioError('Some settings could not be restored: ' + '; '.join(failures))

    def layout_file(self):
        """Resolve the saved desktop layout path."""
        return self.safe(self.state.parent / 'rtd-themes/layout.json')

    def prior_layout(self):
        """Read the layout in effect before the current preset."""
        previous = read_json(self.layout_file(), None)
        if previous is not None:
            icons = moved_media()[1][PANEL_ICON]

            for pref in previous.get('preferences', []):
                if tuple(pref[:2]) == PANEL_ICON:
                    pref[2:] = [icons.get(value, value) for value in pref[2:]]

            return previous
        # The previous release captured layout settings for Undo, but did not
        # keep a separate baseline. Reuse that snapshot on the first upgrade.
        from desktop import DASH, DASH_SCHEMAS, LISTS, SHELL as GNOME_SHELL
        from gi.repository import GLib
        record = read_json(self.state / 'last.json', {})
        name = record.get('snapshot', '')
        if not re.fullmatch(r'\d{8}-\d{6}-[0-9a-f]{8}', name):
            return {}
        folder = self.safe(self.state / 'history' / name)
        saved = read_json(folder / 'snapshot.json', {}).get('settings', [])
        _, moves = moved_media()
        prefs = [[schema, key, moves.get((schema, key), {}).get(value, value), self.settings.get(schema, key)]
                 for schema, key, value in saved if schema in DASH_SCHEMAS and self.settings.has(schema, key)]
        if not prefs:
            return {}
        baseline = {'preferences': prefs}

        for schema, key, value in saved:
            if schema == GNOME_SHELL and key in LISTS:
                items = GLib.Variant.parse(None, value, None, None).unpack()
                baseline[key] = [item for item in items if item in DASH]

        return baseline

    def transaction(self, changes, gtk4=None, reset_gtk4=False, look=None, plus_style=None, compact=None, defaults=False,
                    complete=False, layout=None, controllers=(), required_extensions=(),
                    success='Appearance applied. Reopen any apps that still show the previous style.', owner=None, login=None):
        """Apply the changes as one reversible operation."""
        from desktop import ensure_overview, transition
        with self.lock():
            pending = self.state / 'pending.json'
            if pending.exists():
                raise StudioError('An interrupted change needs recovery. Run rtd-theme-studio recover.')
            previous = None
            shell_value = next((v for s, k, v in changes if (s, k) == (SHELL, 'name')), None)
            if complete or layout:
                previous = self.prior_layout()
                changes, next_layout = transition(self.settings, changes, previous, layout)
            elif shell_value is not None:
                from desktop import restyle_panel
                from gi.repository import GLib
                name = GLib.Variant.parse(None, shell_value, None, None).unpack()
                prior = self.prior_layout()
                paint, next_layout = restyle_panel(self, prior, name)
                if paint:
                    previous = prior
                    changes = paint + changes

            for schema, key, value in changes:
                self.settings.check(schema, key, value)

            from gtk4_styles import (COMPACT_START, PLUS_START, PLUS_END, compact_gtk3,
                                     default_overrides, highlight_css, split_block)
            # Plan the reset and replacement together. Never call reset()
            # separately: that would drop the previous Look's Undo history.
            clean = defaults or complete
            overrides = None
            if defaults:
                overrides = default_overrides(self.config)
            elif complete:
                from gtk4_styles import full_look_overrides
                overrides = full_look_overrides(self.config, look, gtk4, compact,
                                                self.safe(self.state / 'gtk4-resources'))
            gtk3 = self.config / 'gtk-3.0/gtk.css'
            edit_gtk3 = False
            plus = {}
            if plus_style is not None:

                for version in ('gtk-3.0', 'gtk-4.0'):
                    path = self.config / version / 'gtk.css'
                    if path.is_symlink() or path.parent.is_symlink():
                        success += f' Kept linked {version} styles unchanged.'
                        continue
                    _, previous_style = split_block(self.safe(path), PLUS_START, PLUS_END)
                    if plus_style or previous_style is not None:
                        plus[version] = previous_style or ''

                if not plus and not changes:
                    if plus_style:
                        raise StudioError('Both GTK styles are linked. The original files were left untouched.')
                    return 'No removable Plus! window colors found.'
            elif (not clean and not gtk3.is_symlink() and not gtk3.parent.is_symlink()
                  and compact is not None):
                existing = gtk3.read_bytes() if gtk3.is_file() else b''
                edit_gtk3 = bool(compact or COMPACT_START.encode() in existing or PLUS_START.encode() in existing)
            folder = self.snapshot(changes, include_gtk4=not clean and bool(gtk4 or reset_gtk4),
                                   include_gtk3=edit_gtk3, layout=previous, defaults=overrides, plus=plus, login=login)
            atomic_json(pending, {'snapshot': folder.name})
            try:
                if login is not None:
                    from sound_themes import set_login
                    set_login(self, login)
                if clean:
                    self.apply_defaults(folder, overrides)
                if edit_gtk3:
                    compact_gtk3(gtk3, compact)
                    if gtk4 or reset_gtk4:
                        highlight_css(gtk3)
                if gtk4 and not clean:
                    from gtk4_styles import stylesheet
                    baseline = self.gtk4_baseline()
                    if not baseline.exists():
                        shutil.copytree(folder, baseline, symlinks=True)
                    target = self.safe(self.config / 'gtk-4.0')
                    target.mkdir(parents=True, exist_ok=True)

                    for name in ('gtk.css', 'gtk-dark.css'):
                        css = target / name
                        css.unlink(missing_ok=True)
                        css.write_text(stylesheet(gtk4, name, self.safe(self.state / 'gtk4-resources')))

                for version in plus:
                    highlight_css(self.config / version / 'gtk.css', plus_style)

                if reset_gtk4 and not clean:
                    self.clear_gtk4()
                if controllers:
                    # Preserve snapshot order for Undo. The extension list must
                    # take effect before the final Shell stylesheet selection.
                    changes = sorted(changes, key=lambda change: change[:2] == (SHELL, 'name'))

                for schema, key, value in changes:
                    if controllers and schema == SHELL and key == 'name':
                        from gnome_extensions import wait_for_controllers
                        wait_for_controllers(controllers)
                    # The saved name may still be correct after Shell lost its
                    # stylesheet. An identical write emits no changed::name.
                    # Refresh inside the existing snapshot/rollback boundary.
                    if (schema == SHELL and key == 'name' and value != quote('')
                            and self.settings.get(schema, key) == value):
                        self.settings.set(schema, key, quote(''))
                    self.settings.set(schema, key, value)
                    if schema == 'org.gnome.shell':
                        from gnome_extensions import settle
                        settle(key)

                if required_extensions:
                    from gnome_extensions import status
                    pending_activation = status(required_extensions)
                    if pending_activation:
                        success = 'Settings saved.' + pending_activation
                if previous is not None:
                    atomic_json(self.layout_file(), next_layout)
                if complete and isinstance(self.settings, Settings):
                    ensure_overview(self.settings)
                record = {'snapshot': folder.name}
                if owner:
                    # A toggle must not undo changes made later, even manually.
                    record['owner'] = owner
                    record['applied'] = [[schema, key, self.settings.get(schema, key)]
                                         for schema, key, _ in changes]
                atomic_json(self.state / 'last.json', record)
            except Exception as error:
                try:
                    self.rollback(folder)
                    pending.unlink()
                except Exception as recovery_error:
                    raise StudioError(f'Change failed: {error}. Recovery also failed: {recovery_error}. Run recover after fixing the session.') from error
                raise StudioError(f'Change failed and was rolled back: {error}') from error
            pending.unlink()
        return success

    def gtk4_baselines(self):
        """Collect saved GTK 4 settings by target."""
        # Older releases kept a private original; the successor shared it
        # with an earlier release. Both can exist after an upgrade.
        return (self.state / 'gtk4-original', self.state.parent / 'rtd-themes/gtk4-original')

    def gtk4_baseline(self):
        """Resolve the baseline for one GTK 4 target."""
        previous, shared = self.gtk4_baselines()
        return self.safe(previous if previous.exists() else shared)

    def apply_defaults(self, folder, overrides):
        """Apply the selected desktop defaults."""
        # A reset is not a switch to a GTK3-only theme. Restoring an old
        # baseline here (or on a subsequent switch) can re-pin dark widgets.

        for baseline in self.gtk4_baselines():
            if baseline.exists():
                self.safe(baseline).rename(folder / baseline.parent.name)

        from gtk4_styles import replace_override

        for relative, contents in overrides.items():
            path = self.config / relative
            if contents is not None:
                self.safe(path.parent).mkdir(parents=True, exist_ok=True)
            replace_override(path, contents)

    def restore_defaults(self, folder, created):
        """Reinstate preferences saved before customization."""
        from gtk4_styles import GTK_FILES

        for relative in GTK_FILES:
            backup = folder / relative
            path = self.config / relative
            if not backup.is_symlink() and not backup.is_file():
                if str(relative) in created and relative.suffix == '.css':
                    if path.parent.is_symlink():
                        raise StudioError(f'Refusing to remove styles in a linked GTK directory: {path.parent}')
                    self.safe(path.parent)
                    path.unlink(missing_ok=True)
                continue
            if path.parent.is_symlink():
                raise StudioError(f'Refusing to restore into a linked GTK directory: {path.parent}')
            self.safe(path.parent).mkdir(parents=True, exist_ok=True)
            # Restore through a sibling so interrupted Undo never leaves a
            # half-written settings file or follows a replacement symlink.
            with tempfile.TemporaryDirectory(dir=path.parent) as stage:
                temporary = Path(stage) / path.name
                shutil.copy2(backup, temporary, follow_symlinks=False)
                temporary.replace(path)

        for baseline in self.gtk4_baselines():
            saved = folder / baseline.parent.name
            if saved.exists():
                if baseline.exists() or baseline.is_symlink():
                    raise StudioError(f'Cannot replace a newer GTK backup: {baseline}')
                saved.rename(self.safe(baseline))

    def clear_gtk4(self):
        """Remove Studio-managed GTK 4 overrides."""
        # Restore the user's original files when removing our override.
        from gtk4_styles import highlight_css
        baseline = self.gtk4_baseline()
        target = self.safe(self.config / 'gtk-4.0')

        for name in ('gtk.css', 'gtk-dark.css'):
            path = target / name
            if path.is_file() and not path.is_symlink() and path.read_text().startswith('/* RTD Theme Studio */'):
                path.unlink()
                original = baseline / 'gtk-4.0' / name
                # A widget theme applied over an OS Look may have captured the
                # generated Look as its baseline. Only Undo should bring it back.
                if original.is_symlink() or (original.is_file() and not original.read_bytes().startswith(
                        b'/* RTD Theme Studio */')):
                    shutil.copy2(original, path, follow_symlinks=False)

        # A first OS look can have been applied on top of a Plus! selection.
        if not (target / 'gtk.css').is_symlink():
            highlight_css(target / 'gtk.css')

    # Public appearance operations

    def apply(self, gtk=None, shell=None, icons=None, cursor=None, mode=None, accent=None,
              wallpaper=None, gtk4=None, gtk4_theme=None, layout=None, desktop_style=None, plus_style=None, complete=False,
              sounds=None, sound_directory=None, login=None, sound_files=None, look=None):
        """Apply the requested set of appearance elements."""
        if gtk:
            from theme_archives import Library
            Library(self).prepare({'gtk': gtk})
        inventory = self.installed() if any((gtk, gtk4, gtk4_theme, shell, icons, cursor, complete)) else {}
        changes = []
        if sounds:
            from sound_themes import changes as sound_changes
            changes.extend(sound_changes(self, sounds, sound_directory, login, sound_files))
        elif complete and sounds is None:
            # A full look without a scheme must not keep playing the last Plus! theme.
            from sound_themes import default_changes
            changes.extend(default_changes(self))
            if changes:
                login = False
        if complete:
            # One preflighted write set: reset omitted appearance components
            # without a visible intermediate reset or a second undo operation.
            if not desktop_style and self.settings.has(WM, 'button-layout'):
                changes.append((WM, 'button-layout', quote(':minimize,maximize,close')))
            if shell is None:
                shell = ''

            for value, key in ((cursor, 'cursor-theme'), (accent, 'accent-color'),
                               (icons, 'icon-theme'), (mode, 'color-scheme')):
                if value is None and self.settings.has(INTERFACE, key):
                    changes.append((INTERFACE, key, self.settings.default(INTERFACE, key)))

        for kind, value, schema, key in [('gtk', gtk, INTERFACE, 'gtk-theme'),
                                         ('icons', icons, INTERFACE, 'icon-theme'),
                                         ('cursor', cursor, INTERFACE, 'cursor-theme'),
                                         ('shell', shell, SHELL, 'name')]:
            if value is None:
                continue
            if not (kind == 'shell' and value == '') and value not in inventory[kind]:
                raise StudioError(f'Install the {kind} variant first: {value}')
            if kind == 'shell' and not value and not self.settings.has(SHELL, 'name'):
                continue
            changes.append((schema, key, quote(value)))
            if complete and kind == 'gtk' and self.settings.has(WM, 'theme'):
                changes.append((WM, 'theme', quote(value)))

        if mode is not None:
            schemes = {'dark': 'prefer-dark', 'light': 'default', 'prefer-light': 'prefer-light'}
            if mode not in schemes:
                raise StudioError('Unknown color preference.')
            changes.append((INTERFACE, 'color-scheme', quote(schemes[mode])))
        if accent is not None:
            if accent not in ACCENTS:
                raise StudioError('Unknown accent color.')
            if not self.settings.has(INTERFACE, 'accent-color'):
                raise StudioError('Native accent colors need GNOME 47 or newer. Leave accent unchanged on this desktop.')
            changes.append((INTERFACE, 'accent-color', quote(accent)))
        notice = ''
        if wallpaper:
            path = Path(wallpaper).expanduser().resolve()
            from wallpapers import FORMATS, for_display, wallpaper_changes
            owned = path.parent == self.assets / 'slideshows' and path.suffix == '.xml' and path.is_file() and path.stem == file_digest(path)
            catalog = path.suffix == '.xml' and path.is_relative_to(presets.ROOT / 'assets/wallpapers')
            if not path.is_file() or not (path.suffix.lower() in FORMATS or owned or catalog):
                raise StudioError('Select an existing picture or a Studio slideshow.')
            wallpaper_keys = wallpaper_changes(self, for_display(self, [path])[0])
            if not wallpaper_keys:
                if not changes and plus_style is None:
                    raise StudioError('This desktop does not support wallpaper settings.')
                notice = ' Wallpaper settings are not available on this desktop.'
            changes.extend(wallpaper_keys)
        gtk4_path = None
        reset_gtk4 = False
        if not look and (gtk4 or gtk4_theme or (not complete and gtk and gtk4 is None)):
            from gtk4_styles import HERE as compatibility
            variant = gtk4_theme or gtk
            theme = inventory['gtk'].get(variant)
            if theme and (Path(theme) / 'gtk-4.0/gtk.css').is_file():
                gtk4_path = Path(theme) / 'gtk-4.0'
            elif theme and variant == 'Windows XP Luna':
                gtk4_path = compatibility
            elif gtk4 or gtk4_theme:
                raise StudioError('Choose an installed theme with GTK4 CSS.')
            elif not complete:
                # A GTK3-only theme must not leave the previous RTD look pinned.
                css = self.config / 'gtk-4.0/gtk.css'
                reset_gtk4 = css.is_file() and not css.is_symlink() and '/* RTD ' in css.read_text()
                notice += ' No GTK4 CSS supplied; modern apps use their default styling.'
        controllers = []
        requested = []
        if layout or shell:
            import gnome_extensions as extensions
            if layout and layout not in extensions.LAYOUTS:
                raise StudioError('Layout must be panel or dock.')
            if shell:
                requested.append(extensions.USER_THEMES)
                controllers = extensions.theme_conflicts(self.settings)
                if controllers:
                    names = ', '.join(extensions.THEME_CONTROLLERS[u] for u in controllers)
                    if not requirements.confirm(
                            f'{names} can replace your Shell theme on unlock. Disable these extensions '
                            'and apply your selection? They stay installed. Undo restores the previous settings.',
                            title='Conflicting Shell themes', action='Disable and apply'):
                        raise requirements.Cancelled('Shell theme change cancelled. Extensions left unchanged.')
                    notice += f' Disabled conflicting extensions: {names}.'
            if layout:
                requested.append(extensions.LAYOUTS[layout])
                if desktop_style in ('classic', 'win10'):
                    requested.append(extensions.APPS_MENU)
            self.safe(self.data / 'gnome-shell/extensions')
            extensions.prepare(self, requested)
            if desktop_style:
                changes += extensions.desktop_settings(self.settings, desktop_style, mode, inventory['icons'][icons])
            changes += extensions.activation(self.settings, requested, controllers=controllers)
        if not changes and not gtk4_path and plus_style is None:
            raise StudioError('No appearance changes selected.')
        if icons:
            from shortcut_icons import install_fallbacks
            install_fallbacks(self, icons)
        from gtk4_styles import COMPACT
        message = self.transaction(changes, gtk4=gtk4_path, reset_gtk4=reset_gtk4, look=look, plus_style=plus_style,
                                   compact=gtk in COMPACT if gtk else None, complete=complete, layout=layout,
                                   controllers=controllers, required_extensions=requested, login=login)
        if sounds:
            from sound_themes import PACKS
            detail = f"Sounds: {PACKS[sounds][0]}."
            if login is True:
                detail += ' Login playback enabled.'
            elif login is False:
                detail += ' Studio login playback disabled.'
            if not any((gtk, icons, wallpaper, shell, complete, accent, cursor, plus_style)):
                return detail
            message += ' ' + detail
        if gtk4_path or look or reset_gtk4:
            from desktop import live_files
            if live_files(self, 'status') == 'on':
                notice += ' Files can update in place once its live extension is loaded.'
            else:
                notice += ' For live updates in Files, enable them in Library or reopen Files after transfers.'
        return message + notice

    def apply_look(self, look_id):
        """Activate a complete saved look."""
        look = next((item for item in looks() if item['id'] == look_id), None)
        if not look:
            saved = read_json(self.assets / 'looks.json', {})
            if look_id not in saved:
                raise StudioError('Unknown look.')
            look = saved[look_id]
            allowed = {'gtk', 'shell', 'icons', 'cursor', 'mode', 'accent', 'wallpaper', 'gtk4', 'gtk4_theme'}
            if not isinstance(look, dict) or not isinstance(look.get('settings'), dict) or set(look['settings']) - allowed:
                raise StudioError('Invalid saved-look settings.')
            if any(not isinstance(value, bool if key == 'gtk4' else str) for key, value in look['settings'].items()):
                raise StudioError('Invalid saved-look setting values.')
            if not isinstance(look.get('families', []), list) or not isinstance(look.get('profiles', {}), dict):
                raise StudioError('Invalid saved-look dependencies.')

            for family in look.get('families', []):
                self.install(family, look.get('profiles', {}).get(family, 'default'))

            values = look['settings']
            if values.get('wallpaper'):
                wallpapers, _ = moved_media()
                values['wallpaper'] = str(wallpapers.get(Path(values['wallpaper']), values['wallpaper']))
            style = next((item for item in looks() + presets.os_looks() if item['id'] == look.get('style')), None)
            if style:
                values['look'] = style
                base = look.get('icon_base')
                if base:
                    if not isinstance(base, str) or base not in self.installed()['icons']:
                        raise StudioError('The saved icon family is missing. Reinstall it in Icons and retry.')
                    values['icons'] = presets.look_icons(self, style, base)
            return self.apply(complete=True, **values)

        for family in (look['theme_family'], look['icon_family']):
            self.install(family)

        registry = self.registry()
        inventory = self.installed()
        def variant(family, kind):
            """Choose a variant matching the requested appearance."""
            available = [Path(path).name for path in registry[family]['paths'] if Path(path).name in inventory[kind]]
            if not available:
                raise StudioError(f'No {kind} variants found for {family}.')
            # Prefer matching light/dark names, then the shortest standard variant.
            def score(name):
                """Rank the available variants."""
                lowered = name.lower()
                matches = ('dark' in lowered) if look['mode'] == 'dark' else ('light' in lowered)
                opposite = ('light' in lowered) if look['mode'] == 'dark' else ('dark' in lowered)
                return (opposite, not matches, 'compact' in lowered, len(name), name)
            return sorted(available, key=score)[0]
        gtk = variant(look['theme_family'], 'gtk')
        icons = presets.look_icons(self, look, variant(look['icon_family'], 'icons'))
        shell = gtk if gtk in inventory['shell'] else ''
        accent = look['accent'] if self.settings.has(INTERFACE, 'accent-color') else None
        message = self.apply(gtk=gtk, shell=shell, icons=icons, mode=look['mode'],
                             accent=accent, wallpaper=str(self.wallpaper(look)), complete=True, look=look)
        if accent is None:
            message += ' Native accent unchanged: this GNOME version has no accent-color setting.'
        return message

    def save_look(self, name):
        """Store the current appearance as a named look."""
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', name) or name in {x['id'] for x in looks()}:
            raise StudioError('Use a unique lowercase look ID (letters, numbers and hyphens, max 64 characters).')
        # Values are strings in GVariant syntax; use GLib rather than evaluating text.
        from gi.repository import GLib
        values = {}

        for field, schema, key in [('gtk', INTERFACE, 'gtk-theme'), ('icons', INTERFACE, 'icon-theme'),
                                    ('cursor', INTERFACE, 'cursor-theme'), ('shell', SHELL, 'name'),
                                    ('accent', INTERFACE, 'accent-color'), ('wallpaper', BACKGROUND, 'picture-uri')]:
            if self.settings.has(schema, key):
                value = GLib.Variant.parse(None, self.settings.get(schema, key), None, None).unpack()
                if field == 'wallpaper':
                    from urllib.parse import urlparse, unquote
                    uri = urlparse(value)
                    if uri.scheme != 'file':
                        continue
                    value = unquote(uri.path)
                values[field] = value

        css = self.config / 'gtk-4.0/gtk.css'
        contents = css.read_text() if css.is_file() else ''
        if contents.startswith('/* RTD Theme Studio */'):

            for theme, path in self.installed()['gtk'].items():
                if path and (Path(path) / 'gtk-4.0/gtk.css').as_uri() in contents:
                    values['gtk4'] = True
                    values['gtk4_theme'] = theme
                    break

        values['mode'] = 'dark' if 'prefer-dark' in self.settings.get(INTERFACE, 'color-scheme') else 'light'
        registry = self.registry()
        selected = {values.get(k) for k in ('gtk', 'icons', 'cursor', 'shell', 'gtk4_theme')}
        base = presets.inherited_icons(self, values.get('icons'))
        selected.add(base)
        style = re.search(r'/\* RTD Look: ([a-z0-9-]+) \*/', contents)
        families = [key for key, entry in registry.items() if any(Path(p).name in selected for p in entry['paths'])]
        with self.lock():
            saved = read_json(self.assets / 'looks.json', {})
            saved[name] = {'settings': values, 'families': families,
                           'profiles': {f: registry[f].get('profile', 'default') for f in families}}
            if style:
                saved[name]['style'] = style[1]
                if base and values['icons'].startswith('RTD-Look-' + style[1] + '-'):
                    saved[name]['icon_base'] = base
            atomic_json(self.assets / 'looks.json', saved)
        return f'Saved {name}.'

    def clear_plus_colors(self):
        """Remove Plus! palette overrides."""
        return self.transaction([], plus_style='', success='Plus! window colors removed. Restart open apps.')

    def reset(self, ubuntu=False):
        """Restore the desktop from its saved defaults."""
        changes = []
        inventory = self.installed()
        if ubuntu and ('Yaru' not in inventory['gtk'] or 'Yaru' not in inventory['icons']):
            raise StudioError('Ubuntu reset requires the Yaru GTK and icon themes to be installed.')

        for schema, keys in [(INTERFACE, ('gtk-theme', 'icon-theme', 'cursor-theme', 'color-scheme', 'accent-color')),
                             (BACKGROUND, ('picture-uri', 'picture-uri-dark', 'picture-options')), (WM, ('theme', 'button-layout')), (SHELL, ('name',))]:

            for key in keys:
                if self.settings.has(schema, key):
                    value = self.settings.default(schema, key)
                    if ubuntu and key in ('gtk-theme', 'theme', 'icon-theme'):
                        value = quote('Yaru')
                    if ubuntu and key == 'color-scheme':
                        value = quote('default')
                    if key == 'name':
                        value = quote('')
                    changes.append((schema, key, value))

        from sound_themes import default_changes
        audio = default_changes(self)
        return self.transaction(changes + audio, defaults=True, complete=True, login=False if audio else None, success=(
            'Desktop defaults restored. Fully quit and reopen apps. For Files, finish any transfers, '
            'run nautilus --quit, then open Files again. Undo restores the previous appearance.'))

    def owns_change(self, owner):
        """Check whether Studio owns the pending change."""
        record = read_json(self.state / 'last.json', {})
        if record.get('owner') != owner or not record.get('applied'):
            return False
        return all(self.settings.get(schema, key) == value for schema, key, value in record['applied'])

    def recover(self, undo=False, owner=None):
        """Recover the last interrupted appearance transaction."""
        with self.lock():
            pointer = self.state / ('last.json' if undo else 'pending.json')
            if undo and (self.state / 'pending.json').exists():
                raise StudioError('Recover the interrupted change before undoing a previous change.')
            if owner and not self.owns_change(owner):
                raise StudioError('The terminal settings changed. Preserving the newer settings.')
            record = read_json(pointer, None)
            if not record:
                raise StudioError('No change available to undo.' if undo else 'No interrupted operation to recover.')
            name = record['snapshot']
            if Path(name).name != name:
                raise StudioError('Invalid recovery snapshot.')
            folder = self.safe(self.state / 'history' / name)
            self.rollback(folder)
            pointer.unlink()
        return 'Previous appearance restored.'

    # Account migration and launchers (never run as administrator)

    def migrate_media(self):
        """Repair only stale RTD settings; never apply a look or replace the Undo pointer."""
        _, moves = moved_media()
        pending = []

        for (schema, key), replacements in moves.items():
            if replacements and self.settings.has(schema, key):
                current = self.settings.get(schema, key)
                if current in replacements:
                    pending.append((schema, key, current, replacements[current]))

        if not pending:
            return
        with self.lock():

            for schema, key, before, after in pending:
                if self.settings.get(schema, key) == before:
                    self.settings.set(schema, key, after)

    def migrate_launchers(self):
        """Refresh generated personal entries that would shadow the moved system launcher."""
        import sound_themes
        if presets.ROOT.name != 'themes':
            return
        old = presets.ROOT.parent / 'modules/Theme-Studio'
        entries = ((self.data / 'applications/rtd-theme-studio.desktop', launcher),
                   (self.config / 'autostart/rtd-studio-sound.desktop', sound_themes.login_text))

        for path, render in entries:
            if path.is_symlink() or not path.is_file() or self.safe(path).read_bytes() != render(old).encode():
                continue
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                candidate = Path(tmp) / path.name
                candidate.write_text(render(HERE))
                candidate.replace(path)

    def add_launcher(self):
        """Register the selected shortcut."""
        path = self.safe(self.data / 'applications/rtd-theme-studio.desktop')
        if path.is_symlink():
            raise StudioError('The app launcher is a symbolic link; refusing to overwrite its target.')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(launcher(HERE))
        return 'Theme Studio Plus! added to your app grid.'


def desktop_argument(path):
    """Quote one literal executable or file argument for an XDG Exec field."""
    if any(c in str(path) for c in ('\r', '\n')):
        raise StudioError('Unsafe launcher path.')
    escaped = str(path).replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%')
    return f'"{escaped}"'


def launcher(folder):
    """Render the same application entry for personal, standalone and managed use."""
    entry = json.loads((HERE / 'tools.json').read_text())['rtd-theme-studio']
    executable = str(folder / 'rtd-theme-studio')
    escaped = desktop_argument(executable)
    if entry['icon'] != 'Media_files/rtd-theme-studio.svg':
        raise StudioError('Unexpected Theme Studio launcher icon.')
    icon = folder / entry['icon']
    return (f"[Desktop Entry]\nType=Application\nName={entry['name']}\n"
            'Comment=Create and manage your GNOME appearance\n'
            f'Exec={escaped}\nTryExec={executable}\nPath={folder}\nIcon={icon}\nTerminal=false\n'
            f"StartupWMClass=org.rtd.ThemeStudio\nOnlyShowIn={entry['only']}\nCategories=X-RTD;Settings;DesktopSettings;\nX-RTD-Managed=true\n")


def quote(value):
    """Quote a value for the generated launcher."""
    return "'" + value.replace('\\', '\\\\').replace("'", "\\'") + "'"


# Interactive terminal and command-line dispatch

def terminal(studio):
    """Dispatch a terminal customization request."""
    actions = ['Browse/apply looks', 'Install a theme/icon family', 'Apply individual elements',
               'Remove a managed family', 'Save current look', 'Undo last change',
               'Reset Ubuntu appearance', 'Reset distribution appearance', 'Recover interrupted change', 'Add to app grid',
               'OS Look', 'Plus! 98', 'Terminal theme', 'Install fonts', 'Undo terminal theme']

    while True:
        print('\nTheme Studio Plus!\n' + '\n'.join(f'{i+1}. {name}' for i, name in enumerate(actions)) + '\n0. Exit')
        choice = input('Choose: ').strip()
        try:
            if choice == '0':
                return
            if choice == '1':
                print('\n'.join(f"{x['id']}: {x['name']}" for x in looks()))
                print('Saved:', ', '.join(read_json(studio.assets / 'looks.json', {})))
                print(studio.apply_look(input('Look ID: ').strip()))
            elif choice == '2':
                print('\n'.join(f"{x['id']}: {x['name']} ({x['kind']})" for x in catalog()))
                family = input('Family ID: ').strip()
                entry = next((e for e in catalog() if e['id'] == family), {})
                print('Profiles: ' + ', '.join(entry.get('profiles', {})))
                profile = input('Profile [default]: ').strip() or 'default'
                print(studio.install(family, profile))
            elif choice == '3':
                inventory = studio.installed()
                values = {}

                for key in ('gtk', 'shell', 'icons', 'cursor'):
                    print(f'{key}: ' + ', '.join(inventory[key]))
                    value = input(f'{key} (blank keeps current): ').strip()
                    if value:
                        values[key] = value

                for key in ('mode', 'accent', 'wallpaper'):
                    value = input(f'{key} (blank keeps current): ').strip()
                    if value:
                        values[key] = value

                values['gtk4'] = False if input('Apply available GTK4 CSS too? [Y/n]: ').lower() == 'n' else None
                print(studio.apply(**values))
            elif choice == '4':
                print(', '.join(studio.registry()))
                print(studio.uninstall(input('Family ID: ').strip()))
            elif choice == '5':
                print(studio.save_look(input('New look ID: ').strip()))
            elif choice in ('6', '7', '8', '9', '10'):
                if choice in ('7', '8') and input('Set aside personal GTK styles and restore defaults? [y/N]: ').lower() != 'y':
                    continue
                action = {'6': lambda: studio.recover(True), '7': lambda: studio.reset(True),
                          '8': studio.reset, '9': studio.recover, '10': studio.add_launcher}[choice]
                print(action())
            elif choice in ('11', '12'):
                collection = presets.os_looks() if choice == '11' else presets.plus_themes()
                print('\n'.join(f"{item['id']}: {item['name']}" for item in collection))
                key = input('Preset ID: ').strip()
                colors = 'accent'
                if choice == '12':
                    colors = input('Window tint: tint with artwork, only, or accent [accent]: ').strip() or 'accent'
                print(presets.apply(studio, 'os' if choice == '11' else 'plus', key, colors=colors))
            elif choice in ('13', '14', '15'):
                import terminal_themes as themes
                import terminal_assets as assets
                if choice == '15':
                    print(themes.undo(studio))
                    continue
                print('Fonts:', ', '.join(assets.FAMILIES))
                if choice == '14':
                    print(assets.install_font(studio, input('Font ID, bundled or microsoft-core: ').strip()))
                    continue
                print('Terminals:', ', '.join(themes.targets()))
                target = input('Terminal [auto]: ').strip() or 'auto'
                print('Colors:', ', '.join(themes.PALETTES))
                palette = input('Palette [unchanged]: ').strip() or None
                shell = input(f'Shell [{themes.default_shell()}]: ').strip() or None
                print('Prompts:', ', '.join(themes.PROMPTS))
                prompt = input('Prompt [keep]: ').strip() or 'keep'
                font = input('Font ID or installed family [unchanged]: ').strip() or None
                size = int(input('Size [12]: ') or '12') if font else 12
                print(themes.apply(studio, target, shell, palette, prompt, font, size))
        except (StudioError, OSError, ValueError, requirements.Cancelled) as error:
            print(f'Error: {error}', file=sys.stderr)


def main(argv=None):
    """Parse and execute a Theme Studio command."""
    import terminal_assets as assets
    import terminal_themes as themes
    import sound_themes
    import wallpapers
    parser = argparse.ArgumentParser(prog='rtd-theme-studio', description=__doc__)
    parser.add_argument('--terminal', action='store_true', help='Open the interactive terminal interface')
    sub = parser.add_subparsers(dest='command')
    live = sub.add_parser('live-files', help='Manage live GTK style updates in GNOME Files')
    live.add_argument('action', choices=('on', 'off', 'status'))
    sub.add_parser('shell-status', help='Check the selected GNOME Shell stylesheet and User Themes copies')
    sub.add_parser('enable-shell-recovery', help='Enable the optional per-user Shell theme check after unlock')
    listing = sub.add_parser('list', help='List catalog, looks, installed components, or managed families')
    listing.add_argument('kind', choices=['catalog', 'looks', 'os', 'plus', 'installed', 'managed', 'terminal', 'fonts', 'sounds', 'wallpapers'])
    listing.add_argument('--search', default='')
    slides = sub.add_parser('slideshow', help='Apply pictures or a category as a native GNOME slideshow')
    slides.add_argument('paths', nargs='*', type=Path)
    slides.add_argument('--category')
    slides.add_argument('--minutes', type=int, default=15)
    slides.add_argument('--fade', type=int, default=5, help='Transition seconds, 0 for instant')
    slides.add_argument('--shuffle', action='store_true')
    slides.add_argument('--appearance', choices=['both', 'light', 'dark'], default='both')

    for name in ('install', 'uninstall', 'apply-look', 'apply-os', 'apply-plus', 'save-look'):
        p = sub.add_parser(name)
        p.add_argument('id')
        if name == 'install':
            p.add_argument('--reinstall', action='store_true', help='Rebuild a managed family, retaining the old files on failure')
            p.add_argument('--profile', default='default', help='Family build profile; see list catalog for supported profiles')
        if name == 'apply-plus':
            colors = p.add_mutually_exclusive_group()
            colors.add_argument('--tint', '--classic-colors', dest='colors', action='store_const', const='tint',
                                help='Add a subtle Plus! tint to light or dark windows with the artwork')
            colors.add_argument('--tint-only', '--colors-only', dest='colors', action='store_const', const='only',
                                help='Tint current windows without changing themes, icons or wallpaper')
            p.set_defaults(colors='accent')
            p.add_argument('--tint-shell', action='store_true', help='Use a matching panel and menu palette via User Themes')
        if name in ('apply-plus', 'apply-os'):
            audio = p.add_mutually_exclusive_group()
            audio.add_argument('--sounds', choices=list(sound_themes.PACKS), help='Override the paired sound theme')
            audio.add_argument('--no-sounds', dest='sounds', action='store_const', const=False,
                               help='Keep existing sound and login settings')

    sub.add_parser('reset-sounds', help='Clear Studio sound associations and login playback')
    sub.add_parser('migrate-launchers', help='Repair moved Studio shortcuts, wallpapers and panel icons')
    sub.add_parser('play-login', help='Play the active Studio login clip without prompts')

    for command in ('apply-sounds', 'preview-sound'):
        p = sub.add_parser(command)
        p.add_argument('pack', choices=list(sound_themes.PACKS))
        p.add_argument('--directory', type=Path, help='Use with local; defaults to ~/bin/LegacyCustomSounds')
        if command == 'apply-sounds':
            p.add_argument('--clip', nargs=2, action='append', metavar=('EVENT', 'FILE'),
                           help='Override an event with a local WAV or Ogg Vorbis file; repeat as needed')
            p.add_argument('--login', action=argparse.BooleanOptionalAction, default=None,
                           help='Enable or remove the managed login sound; omit to keep current behavior')
        else:
            p.add_argument('--event', default='desktop-login', choices=list(sound_themes.ALIASES))

    term = sub.add_parser('apply-terminal', help='Style a default terminal profile and/or interactive prompt')
    term.add_argument('--target', choices=['auto', *themes.TARGETS], default='auto')
    term.add_argument('--shell', choices=themes.SHELLS)
    term.add_argument('--palette', choices=themes.PALETTES)
    term.add_argument('--prompt', choices=themes.PROMPTS, default='keep')
    term.add_argument('--font', help='Font catalog ID or installed monospace family')
    term.add_argument('--size', type=int, default=12)
    sub.add_parser('undo-terminal', help='Recover or undo the last terminal change')
    oem = sub.add_parser('oem-terminal', help='Inspect, enable or restore the RTD terminal preset')
    oem.add_argument('action', choices=('status', 'on', 'off'))
    sub.add_parser('install-plasma', help='Install bundled Plasma themes for this account')
    fonts = sub.add_parser('install-font', help='Install a bundled or online font family')
    fonts.add_argument('id', choices=[*assets.FAMILIES, 'bundled', 'microsoft-core'])
    apply = sub.add_parser('apply', help='Mix individual installed components')

    for key in ('gtk', 'shell', 'icons', 'cursor', 'wallpaper'):
        apply.add_argument('--' + key)

    apply.add_argument('--mode', choices=['light', 'dark'])
    apply.add_argument('--accent', choices=ACCENTS)
    apply.add_argument('--gtk4', action=argparse.BooleanOptionalAction, default=None,
                       help='Require GTK4 CSS, or leave it alone with --no-gtk4 (default: automatic)')
    apply.add_argument('--gtk4-theme', help='Use a different installed theme for GTK4 CSS')
    sub.add_parser('clear-plus-colors', help='Remove only the Plus! GTK color overlay')
    reset = sub.add_parser('reset', help='Restore desktop defaults and set aside user GTK styles and theme settings (undoable)')
    reset.add_argument('--ubuntu', action='store_true')

    for name in ('undo', 'recover', 'add-launcher'):
        sub.add_parser(name)

    args = parser.parse_args(argv)
    if args.terminal and args.command:
        parser.error('--terminal cannot be combined with a subcommand')
    try:
        if os.geteuid() == 0:
            raise StudioError('Run Theme Studio Plus! as your logged-in desktop user, without sudo.')
        studio = Studio()
        if args.command == 'live-files':
            from desktop import live_files
            print(live_files(studio, args.action))
            return 0
        if args.command == 'shell-status':
            from gnome_extensions import shell_status
            print(json.dumps(shell_status(studio, include_log=True), indent=2))
            return 0
        if args.command == 'enable-shell-recovery':
            from gnome_extensions import enable_recovery
            print(enable_recovery(studio))
            return 0
        if args.command == 'slideshow':
            paths = args.paths
            if args.category:
                groups = wallpapers.collections()
                if args.category not in groups:
                    raise StudioError('Choose a category: ' + ', '.join(groups))
                paths = groups[args.category] + paths
            print(wallpapers.apply(studio, paths, minutes=args.minutes, fade=args.fade,
                                   shuffle=args.shuffle, appearance=args.appearance))
            return 0
        if args.command == 'list':
            data = {'wallpapers': lambda: [dict(category=k, name=p.stem, path=str(p))
                                            for k, paths in wallpapers.collections().items() for p in paths],
                    'catalog': catalog, 'os': presets.os_looks, 'plus': presets.plus_themes,
                    'looks': lambda: looks() + [{'id': k, **v} for k, v in read_json(studio.assets / 'looks.json', {}).items()],
                    'terminal': lambda: dict(targets=themes.targets(), prompts=themes.PROMPTS, palettes=themes.PALETTES),
                    'sounds': lambda: {key: value[0] for key, value in sound_themes.PACKS.items()},
                    'fonts': lambda: dict(assets.FAMILIES, bundled='All bundled mono Nerd Fonts',
                                          **{'microsoft-core': 'Microsoft Core Fonts for the Web'}),
                    'installed': studio.installed, 'managed': studio.registry}[args.kind]()
            if args.search:
                if isinstance(data, list):
                    data = [v for v in data if args.search.lower() in json.dumps(v).lower()]
                else:
                    data = {k: v for k, v in data.items() if args.search.lower() in (k + json.dumps(v)).lower()}
            print(json.dumps(data, indent=2))
            return 0
        if args.command == 'migrate-launchers':
            studio.migrate_launchers()
            studio.migrate_media()
            return 0
        if args.command == 'play-login':
            sound_themes.play_login(studio)
            return 0
        if args.command == 'reset-sounds':
            print(sound_themes.reset(studio))
            return 0
        if args.command == 'preview-sound':
            print(sound_themes.preview(args.pack, args.event, args.directory))
            return 0
        if args.command == 'apply-terminal':
            print(themes.apply(studio, args.target, args.shell, args.palette, args.prompt, args.font, args.size))
            return 0
        if args.command == 'oem-terminal':
            print(themes.oem_terminal(studio, args.action))
            return 0
        if args.command == 'undo-terminal':
            print(themes.undo(studio))
            return 0
        if args.command == 'install-plasma':
            from theme_archives import Library
            print(Library(studio).install_plasma())
            return 0
        if args.command == 'install-font':
            print(assets.install_font(studio, args.id))
            return 0
        desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
        if desktop and 'gnome' not in desktop and 'ubuntu' not in desktop:
            raise StudioError('Theme Studio Plus! targets GNOME. Use your desktop’s native appearance settings.')
        if args.terminal:
            terminal(studio)
        elif not args.command:
            from studio_gtk import launch
            launch(studio)
        elif args.command == 'apply-sounds':
            print(studio.apply(sounds=args.pack, sound_directory=args.directory, login=args.login,
                               sound_files=dict(args.clip or [])))
        elif args.command in ('apply-os', 'apply-plus'):
            print(presets.apply(studio, args.command.removeprefix('apply-'), args.id, tint_shell=getattr(args, 'tint_shell', False),
                                colors=getattr(args, 'colors', 'accent'), sounds=getattr(args, 'sounds', None)))
        elif args.command == 'apply':
            print(studio.apply(**{k: v for k, v in vars(args).items() if k not in ('command', 'terminal')}))
        else:
            actions = {'install': lambda: studio.install(args.id, args.profile, reinstall=args.reinstall), 'uninstall': lambda: studio.uninstall(args.id),
                       'apply-look': lambda: studio.apply_look(args.id), 'save-look': lambda: studio.save_look(args.id),
                       'reset': lambda: studio.reset(args.ubuntu), 'undo': lambda: studio.recover(True),
                       'recover': studio.recover, 'add-launcher': studio.add_launcher,
                       'clear-plus-colors': studio.clear_plus_colors}
            print(actions[args.command]())
        return 0
    except requirements.Cancelled as error:
        print(error, file=sys.stderr)
        return 125
    except (StudioError, OSError, ValueError, tarfile.TarError) as error:
        print(f'Theme Studio Plus!: {error}', file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        return 130


if __name__ == '__main__':
    # The GTK frontend and the shared archive reader import this same backend.
    sys.modules['studio'] = sys.modules[__name__]
    sys.exit(main())
