#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  gtk4_styles.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Generate reversible GTK styles and select readable palette foregrounds.
#:: Value:        Keep user CSS outside managed blocks intact.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio apply-plus jazz --tint-only
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Generate reversible GTK styles and select readable palette foregrounds.

Use rtd-theme-studio apply-plus jazz --tint-only or clear-plus-colors. Python 3 and PyGObject;
8% tint on windows, 4% on content; no elevation or additional prompts. Managed markers preserve
unrelated CSS on partial changes. A full Look or reset suspends user CSS and
filters theme keys in GTK 3/4 settings; Studio snapshots originals for Undo.
Full Looks such as apply-look slate-dark use a translucent tint, not a
fixed GTK4 palette. OS presets add scoped controls, Files navigation and selection styles.
Use Widget Themes or Customize to explicitly import a complete GTK4 stylesheet.
"""
import hashlib
from pathlib import Path
import re
import tempfile

ACCENTS = ('blue', 'teal', 'green', 'yellow', 'orange', 'red', 'pink', 'purple', 'slate')
COLORS = ('#3584e4', '#2190a4', '#3a944a', '#c88800', '#ed5b00', '#e62d42', '#d56199', '#9141ac', '#6f8396')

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
        """Decode a saved GTK setting."""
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
    """Remove obsolete managed style fragments."""
    return re.sub(r'(?m)^\s*(?:-(?:Gtk|NaTrayApplet|UnityDecoration|gtk-outline-radius|treeview-)[\w-]*:|'
                  r'background-image: -gtk-gradient\()[^;]*;', '', text)


def prepare_legacy(source):
    """Prepare the older GTK compatibility layer."""
    # GTK loads a named theme before user CSS. Clean newly staged files too,
    # so the first pass does not emit GTK3-only property errors on launch.
    path = source / 'gtk-4.0/gtk.css'
    if path.is_file() and not path.is_symlink() and not path.parent.is_symlink():
        text = path.read_text()
        if '-UnityDecoration-' in text:
            path.write_text(CLEANED + '\n' + clean_legacy(text))


def stylesheet(theme_dir, name, cache):
    """Render the stylesheet for the selected appearance."""
    text = theme_css(theme_dir, name, cache)
    if theme_dir == HERE or theme_dir.parent.name in COMPACT:
        text += '\n' + (HERE / 'compact.css').read_text() + (HERE / 'compact-controls.css').read_text()
    if theme_dir.parent.name.startswith('Graphite'):
        # Graphite paints the inverse surface on the modern Files sidebar,
        # even when selected directly from Themes rather than as a full Look.
        text += """
window.background.nautilus-window .sidebar-pane toolbarview > scrolledwindow,
window.background.nautilus-window .sidebar-pane toolbarview > placessidebar > scrolledwindow {
  background: @theme_bg_color; color: @theme_fg_color;
}
window.background.nautilus-window .sidebar-pane .navigation-sidebar > row label,
window.background.nautilus-window .sidebar-pane .navigation-sidebar > row image {
  color: @theme_fg_color;
}
"""
    return text


def theme_css(theme_dir, name, cache):
    """Build CSS for the requested theme."""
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
    if theme_dir.parent.name.startswith('Orchis'):
        # GTK named colors cannot contain CSS var(). Fix the user import
        # without modifying the installed family or breaking relative URLs.
        text = source.read_text()
        cleaned = re.sub(r'(@define-color theme_(?:unfocused_)?selected_bg_color )var\(--accent-bg-color\);',
                         r'\1@accent_color;', text)
        if cleaned != text:
            cleaned = cleaned.replace('url("assets/', f'url("{theme_dir.as_uri()}/assets/')
            return f'{MARKER}\n/* {source.as_uri()} */\n{cleaned}\n'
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
    """Preserve settings unrelated to theme selection."""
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
    """Separate managed CSS from user rules."""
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
    """Render compact controls for GTK 3."""
    return managed_block(path, COMPACT_START, COMPACT_END,
                         (HERE / 'compact.css').read_text() if enabled else '')


def luminance(color):
    """Calculate relative brightness for contrast selection."""
    if not re.fullmatch('#[0-9a-fA-F]{6}', color):
        raise ValueError('Invalid Plus! color.')
    channels = [int(color[n:n+2], 16) / 255 for n in (1, 3, 5)]
    return sum(weight * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
               for weight, v in zip((.2126, .7152, .0722), channels))


def palette_ink(color):
    """Legacy accent-only styling; keep existing Shell files byte-compatible."""
    return '#101010' if luminance(color) > .18 else '#ffffff'


TINT_STRENGTH = .08


def tint_sample(base, tint):
    """Preview a translucent wash over an example surface, not a forced GTK color."""
    def blend(i):
        """Interpolate the two palette colors."""
        start, end = int(base[i:i+2], 16), int(tint[i:i+2], 16)
        return round(start + (end - start) * TINT_STRENGTH)
    return '#' + ''.join(f'{blend(i):02x}' for i in (1, 3, 5))


def plus_css(color, tint=None, *, scope=''):
    """Let GTK paint each surface, then softly tint it in either light or dark mode."""
    if tint:
        if not re.fullmatch('#[0-9a-fA-F]{6}', tint):
            raise ValueError('Invalid Plus! tint.')
        # Use the actual background beneath the wash, not a guessed desktop
        # preference. Applications can independently follow light or dark mode.
        # Avoid title bars, buttons, selection states, icons and text colors.
        def wash(strength):
            """Tint the base surface with the selected accent."""
            stop = f'alpha({tint}, {strength})'
            return f'background-image: linear-gradient({stop}, {stop});'
        window = scope or 'window'
        child = scope + ' ' if scope else ''
        return f"""{window}.background, {child}.navigation-sidebar, {child}.sidebar, {child}popover > contents {{
  {wash(TINT_STRENGTH)}
}}
{child}.view, {child}entry, {child}.card, {child}.boxed-list {{
  {wash(TINT_STRENGTH / 2)}
}}
"""
    ink = palette_ink(color)
    text = f'''@define-color accent_bg_color {color};
@define-color accent_fg_color {ink};
@define-color theme_selected_bg_color {color};
@define-color theme_selected_fg_color {ink};
'''
    return text + f'''selection, row:selected, listview > row:selected, button.suggested-action,
switch:checked, progressbar progress, scale highlight {{
  background-color: {color};
  color: {ink};
}}
'''


def highlight_css(path, text=''):
    """Render highlight rules with legible foreground colors."""
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f'Cannot edit a linked GTK style: {path}')
    return managed_block(path, PLUS_START, PLUS_END, text)


def look_surfaces(dark):
    """Approximate native GNOME surfaces for the desktop card only."""
    return (('#27272b', '#f7f7fa', '#343438', '#3c3c40') if dark else
            ('#ffffff', '#28282d', '#eff0f3', '#fafafa'))


def full_look_overrides(config, look, gtk4, compact, cache):
    """Plan removals and replacements together, before writing the Undo snapshot."""
    overrides = default_overrides(config)
    if look:
        overrides[Path('gtk-4.0/gtk.css')] = look_css(look).encode()
    elif gtk4:
        # Only a saved custom selection can explicitly request a complete import.

        for name in ('gtk.css', 'gtk-dark.css'):
            overrides[Path('gtk-4.0') / name] = stylesheet(gtk4, name, cache).encode()

    if compact:
        overrides[Path('gtk-3.0/gtk.css')] = (
            COMPACT_START + (HERE / 'compact.css').read_text() + COMPACT_END).encode()
    return overrides


def look_css(look):
    """Leave surfaces and interactive controls to GTK's live color scheme."""
    css = f"{MARKER}\n/* RTD Look: {look['id']} */\n"
    # GTK keeps its startup provider for the lifetime of the process.
    # Files with live updates enabled opt out of this static copy and use
    # only the replaceable provider supplied by rtd_live_files.py.
    scope = 'window:not(.rtd-live-files)'
    if 'layout' not in look:
        # Use the same slot as Plus! so its tint replaces this wash instead
        # of fighting two selectors at different CSS specificity levels.
        tint = plus_css(look['color'], look['color'], scope=scope)
        return css + PLUS_START + tint + PLUS_END

    # OS looks retain distinctive controls without importing application-wide
    # foregrounds, backgrounds or window metrics from third-party themes.
    if look['layout'] == 'dock':
        # Paint circles at a fixed radius, not 50% of a button stretched by
        # the header bar. The hit area and accessible actions stay native.

        for action, color in [('close', '#ff605c'), ('minimize', '#ffbd44'), ('maximize', '#00ca4e')]:
            css += f"""
{scope} headerbar windowcontrols button.{action} > image {{
  background: radial-gradient(circle, {color} 7px, transparent 7.5px);
  color: transparent;
}}
{scope} headerbar windowcontrols button.{action}:hover > image {{ color: #242424; }}
"""

        return css + f"""
{scope} headerbar windowcontrols.start > button {{
  background: none; padding: 0; min-width: 20px; margin: 0 1px;
}}
{scope} headerbar windowcontrols.start > button > image {{
  min-width: 16px; padding: 2px; margin: 0;
}}
{scope}.nautilus-window .navigation-sidebar > row:selected,
{scope}.nautilus-window .sidebar-pane row:selected {{
  border-radius: 6px; background: alpha(#3488ef, .24);
}}
"""

    # Do not import a legacy GTK 3 port into all libadwaita widgets.
    # The templates contain only window-rooted selectors; preserve names
    # such as .nautilus-window when adding the live Files guard.
    classic = look['id'].startswith('classic-')
    sheets = ['compact.css', 'compact-controls.css', 'classic.css'] if classic else ['windows10.css']
    rules = ''.join((HERE / sheet).read_text() for sheet in sheets)
    if classic:
        rules = rules.replace('#000080', look['color'])
    css += re.sub(r'(?<![\w-])window\b', scope, rules)
    return css + f"""
{scope}.csd, {scope}.csd > decoration, {scope}.csd > contents,
{scope} headerbar, {scope} headerbar windowcontrols button,
{scope} headerbar windowcontrols button > image {{ border-radius: 0; }}
"""
