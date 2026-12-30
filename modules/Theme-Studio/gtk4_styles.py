"""Generate reversible GTK styles and select readable palette foregrounds.

Use rtd-theme-studio apply-plus jazz --colors-only or clear-plus-colors. Python 3 and PyGObject;
user styles only, no elevation or additional prompts. Managed markers preserve
unrelated CSS on normal look changes. Explicit reset suspends user CSS and
filters theme keys in GTK 3/4 settings; Studio snapshots originals for Undo.
"""
import hashlib
from pathlib import Path
import re
import tempfile

HERE = Path(__file__).resolve().parent / 'gtk4'
MARKER = '/* RTD Theme Studio */'
COMPACT = {'Windows-95', 'RTD-Classic-Dark', 'Windows XP Luna', 'OS-2-Warp-4', 'Solaris-9'}
COMPACT_START = '\n/* RTD compact title bars */\n'
COMPACT_END = '/* End RTD compact title bars */\n'
LEGACY = {'Windows-95', 'RTD-Classic-Dark', 'Windows-10', 'OS-2-Warp-4', 'Solaris-9', 'Windows-10-Dark'}


def unpack_resources(bundle, cache):
    """Libadwaita doesn't register gtk.gresource when loading user CSS."""
    from gi.repository import Gio, GLib

    target = cache / hashlib.sha256(bundle.read_bytes()).hexdigest()
    if target.is_dir():
        return target
    cache.mkdir(parents=True, exist_ok=True)
    total = 0

    def unpack(prefix, dest):
        nonlocal total
        for child in resources.enumerate_children(prefix, 0):
            name = child.removesuffix('/')
            if not name or name in ('.', '..') or '/' in name:
                raise ValueError('Invalid GTK resource name.')
            path = dest / name
            if child.endswith('/'):
                path.mkdir()
                unpack(prefix + child, path)
                continue
            key = prefix + child
            total += resources.get_info(key, 0).size
            if total > 128 * 2**20:
                raise ValueError('Theme resources exceed 128 MiB.')
            contents = resources.lookup_data(key, 0).get_data()
            if name.endswith('.css'):
                contents = contents.replace(b'resource:///', (target.as_uri() + '/').encode())
            path.write_bytes(contents)

    try:
        resources = Gio.Resource.load(str(bundle))
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            stage = Path(tmp) / 'resources'
            stage.mkdir()
            unpack('/', stage)
            stage.rename(target)
    except GLib.Error as error:
        raise ValueError(f'Could not load {bundle}: {error}') from error
    return target


CLEANED = '/* RTD GTK4 compatibility */'


def clean_legacy(text):
    return re.sub(r'(?m)^\s*(?:-(?:Gtk|NaTrayApplet|UnityDecoration|gtk-outline-radius|treeview-)[\w-]*:|'
                  r'background-image: -gtk-gradient\()[^;]*;', '', text)


def prepare_legacy(source):
    # GTK loads a named theme before user CSS. Clean newly staged files too,
    # so the first pass does not emit GTK3-only property errors on launch.
    path = source / 'gtk-4.0/gtk.css'
    if path.is_file() and not path.is_symlink() and not path.parent.is_symlink():
        text = path.read_text()
        if '-UnityDecoration-' in text:
            path.write_text(CLEANED + '\n' + clean_legacy(text))


def stylesheet(theme_dir, name, cache):
    text = theme_css(theme_dir, name, cache)
    if theme_dir == HERE or theme_dir.parent.name in COMPACT:
        text += '\n' + (HERE / 'compact.css').read_text() + (HERE / 'compact-controls.css').read_text()
    return text


def theme_css(theme_dir, name, cache):
    source = theme_dir / name
    if not source.is_file():
        source = theme_dir / 'gtk.css'
    if theme_dir == HERE:
        return MARKER + '\n' + (HERE / 'legacy.css').read_text() + (HERE / 'luna.css').read_text()
    bundle = theme_dir / 'gtk.gresource'
    if bundle.is_file() and 'resource:///' in source.read_text():
        resources = unpack_resources(bundle, cache)
        text = source.read_text().replace('resource:///', resources.as_uri() + '/')
        return f'{MARKER}\n/* {source.as_uri()} */\n{text}\n'
    if theme_dir.parent.name in LEGACY:
        text = source.read_text()
        if '-UnityDecoration-' in text or text.startswith(CLEANED):
            # The legacy pack's GTK 4 ports still contain GTK 3-only properties.
            # Inline just these ports, retaining their original asset locations.
            text = clean_legacy(text)
            text = text.replace('url("assets/', f'url("{theme_dir.as_uri()}/assets/')
            return f'{MARKER}\n/* {source.as_uri()} */\n{text}\n' + (HERE / 'legacy.css').read_text()
    return f'{MARKER}\n@import url("{source.as_uri()}");\n'


PLUS_START = '\n/* RTD Plus! highlight */\n'
PLUS_END = '/* End RTD Plus! highlight */\n'


# User-priority GTK files override the desktop even in a fresh process.
# Keep non-appearance settings, comments, line endings and other groups intact.
THEME_KEYS = {b'gtk-theme-name', b'gtk-icon-theme-name', b'gtk-cursor-theme-name',
              b'gtk-application-prefer-dark-theme', b'gtk-color-scheme', b'gtk-decoration-layout'}
GTK_FILES = tuple(Path(version) / name for version in ('gtk-3.0', 'gtk-4.0')
                  for name in ('gtk.css', 'gtk-dark.css', 'settings.ini'))


def without_theme_keys(contents):
    settings = False
    kept = []
    for line in contents.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith(b'['):
            settings = stripped == b'[Settings]'
        key, separator, _ = stripped.partition(b'=')
        if settings and separator and key.strip() in THEME_KEYS:
            continue
        kept.append(line)
    return b''.join(kept)


def default_overrides(config):
    """Plan a clean reset without following a CSS link or modifying its source."""
    edits = {}
    for relative in GTK_FILES:
        path = config / relative
        if path.parent.is_symlink():
            raise ValueError(f'Cannot safely reset a linked GTK directory: {path.parent}')
        if path.is_symlink():
            if path.name == 'settings.ini':
                raise ValueError(f'Cannot safely reset linked GTK preferences: {path}')
            edits[relative] = None
        elif path.is_file():
            if path.name == 'settings.ini':
                before = path.read_bytes()
                after = without_theme_keys(before)
                if after != before:
                    edits[relative] = after
            else:
                edits[relative] = None
        elif path.exists():
            raise ValueError(f'Expected a GTK configuration file: {path}')
    return edits


def replace_override(path, contents):
    """Replace a GTK file atomically, or detach only the named directory entry."""
    if contents is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        temporary = Path(stage) / path.name
        temporary.write_bytes(contents)
        temporary.chmod(0o600)
        temporary.replace(path)


def split_block(path, start_marker, end_marker):
    text = path.read_bytes() if path.exists() else b''
    before, start, tail = text.partition(start_marker.encode())
    if start:
        body, end, after = tail.partition(end_marker.encode())
        if not end:
            raise ValueError(f'Incomplete RTD styling in {path}. Restore the closing comment and retry.')
        return before + after, body.decode()
    return text, None


def managed_block(path, start_marker, end_marker, contents):
    """Keep personal styles and edits outside the RTD section intact."""
    if path.is_symlink():
        return False
    text, previous = split_block(path, start_marker, end_marker)
    if contents:
        text += (start_marker + contents + end_marker).encode()
    if previous is not None or contents:
        replace_override(path, text or None)
    return True


def compact_gtk3(path, enabled):
    return managed_block(path, COMPACT_START, COMPACT_END,
                         (HERE / 'compact.css').read_text() if enabled else '')


def luminance(color):
    if not re.fullmatch('#[0-9a-fA-F]{6}', color):
        raise ValueError('Invalid Plus! color.')
    channels = [int(color[n:n+2], 16) / 255 for n in (1, 3, 5)]
    return sum(weight * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
               for weight, v in zip((.2126, .7152, .0722), channels))


def palette_ink(color, preferred=None):
    """Keep the original foreground when legible, otherwise use black or white."""
    background = luminance(color) + .05
    if preferred is None:
        # Keep existing accent-only Shell files byte-compatible on upgrade.
        return '#101010' if background > .23 else '#ffffff'
    foreground = luminance(preferred) + .05
    if max(background, foreground) / min(background, foreground) >= 4.5:
        return preferred
    return '#000000' if background / .05 >= 1.05 / background else '#ffffff'


def plus_css(color, palette=None):
    """GTK 3/4 paint only: no theme imports, images, fonts or geometry changes."""
    if palette:
        color, ink = palette['selection']
    else:
        ink = palette_ink(color)
    text = f'''@define-color accent_bg_color {color};
@define-color accent_fg_color {ink};
@define-color theme_selected_bg_color {color};
@define-color theme_selected_fg_color {ink};
'''
    if palette:
        # Keep application-specific content (e.g. terminals) and stateful
        # controls such as destructive buttons out of broad wildcard rules.
        button = 'button:not(.flat):not(.destructive-action):not(.suggested-action):not(:disabled)'
        for role, selectors in (
            ('face', 'window.background, .navigation-sidebar, .sidebar, .toolbar, .statusbar'),
            ('face', button),
            ('selection', f'{button}:hover, {button}:active, {button}:checked'),
            ('view', '.view, textview text, entry, list, listview, gridview, .card, .boxed-list'),
            ('menu', 'menubar, menu, popover > contents, popover.background'),
            ('title', 'headerbar, .titlebar, window headerbar'),
            ('inactive', 'headerbar:backdrop, .titlebar:backdrop, window headerbar:backdrop'),
            ('tooltip', 'tooltip'),
            ('selection', 'menuitem:hover, modelbutton:hover, .view:selected, gridview > child:selected'),
        ):
            bg, fg = palette[role]
            # Some GTK themes paint an opaque gradient over the declared
            # background. Keep foreground/background paired on those controls.
            paint = 'background-image: none; ' if role in ('title', 'inactive') or selectors.startswith('button') else ''
            text += f'{selectors} {{ {paint}background-color: {bg}; color: {fg}; }}\n'
        text += ('headerbar .title, headerbar .subtitle, tooltip label, '
                 '.navigation-sidebar row:not(:selected), popover modelbutton:not(:hover) { color: inherit; }\n')
    return text + f'''selection, row:selected, listview > row:selected, button.suggested-action,
switch:checked, progressbar progress, scale highlight {{
  background-color: {color};
  color: {ink};
}}
'''


def highlight_css(path, text=''):
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f'Cannot edit a linked GTK style: {path}')
    return managed_block(path, PLUS_START, PLUS_END, text)
