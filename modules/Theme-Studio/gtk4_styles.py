"""Generate reversible GTK styles and select readable palette foregrounds.

Use rtd-theme-studio apply-plus jazz --tint-only or clear-plus-colors. Python 3 and PyGObject;
8% tint on windows, 4% on content; no elevation or additional prompts. Managed markers preserve
unrelated CSS on normal look changes. Explicit reset suspends user CSS and
filters theme keys in GTK 3/4 settings; Studio snapshots originals for Undo.
Full Looks and OS presets such as apply-os win10-light add Files surfaces
after the GTK import, using the same colors as the gallery. The optional
Files extension reuses this renderer for live light/dark and accent changes.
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


def palette_ink(color):
    """Legacy accent-only styling; keep existing Shell files byte-compatible."""
    return '#101010' if luminance(color) > .18 else '#ffffff'


TINT_STRENGTH = .08


def tint_sample(base, tint):
    """Preview a translucent wash over an example surface, not a forced GTK color."""
    def blend(i):
        start, end = int(base[i:i+2], 16), int(tint[i:i+2], 16)
        return round(start + (end - start) * TINT_STRENGTH)
    return '#' + ''.join(f'{blend(i):02x}' for i in (1, 3, 5))


def plus_css(color, tint=None):
    """Let GTK paint each surface, then softly tint it in either light or dark mode."""
    if tint:
        if not re.fullmatch('#[0-9a-fA-F]{6}', tint):
            raise ValueError('Invalid Plus! tint.')
        # Use the actual background beneath the wash, not a guessed desktop
        # preference. Applications can independently follow light or dark mode.
        # Avoid title bars, buttons, selection states, icons and text colors.
        def wash(strength):
            stop = f'alpha({tint}, {strength})'
            return f'background-image: linear-gradient({stop}, {stop});'
        return f"""window.background, .navigation-sidebar, .sidebar, popover > contents {{
  {wash(TINT_STRENGTH)}
}}
.view, entry, .card, .boxed-list {{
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
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f'Cannot edit a linked GTK style: {path}')
    return managed_block(path, PLUS_START, PLUS_END, text)


def look_surfaces(dark):
    """Files surface, foreground, sidebar and header used by both the card and GTK."""
    return (('#27272b', '#f7f7fa', '#343438', '#3c3c40') if dark else
            ('#ffffff', '#28282d', '#eff0f3', '#fafafa'))


def os_surfaces(style, dark):
    """Match the OS previews without replacing each family's window controls."""
    if style == 'classic':
        return (('#232529', '#f5f5f5', '#373b40', '#183a92') if dark else
                ('#ffffff', '#111111', '#c0c0c0', '#000080'))
    if style == 'win10':
        return (('#202020', '#ffffff', '#292929', '#191919') if dark else
                ('#ffffff', '#171717', '#f3f3f3', '#ffffff'))
    return (('#242424', '#dedede', '#333333', '#333333') if dark else
            ('#ffffff', '#252525', '#f2f2f2', '#fafafa'))


def look_css(look):
    """Finish the family import at user priority, including modern Adwaita split views."""
    style = look['id'].split('-')[0] if 'layout' in look else None
    dark = look['mode'] == 'dark'
    bg, ink, side, head = os_surfaces(style, dark) if style else look_surfaces(dark)
    title_ink = '#ffffff' if style == 'classic' else ink
    accent = look['color']
    contrast = palette_ink(accent)
    controls = ('window.background headerbar windowcontrols > '
                'button:not(.raised):not(.suggested-action):not(.destructive-action):not(.opaque)')
    # GTK 4.16+ uses CSS variables for Libadwaita widgets. Older GTK4
    # understands named colors only, so never feed it variable declarations.
    try:
        import gi
        gi.require_version('Gtk', '4.0')
        from gi.repository import Gtk
        variables = Gtk.get_minor_version() >= 16
    except (ImportError, ValueError):
        variables = False
    modern = f"""
:root {{
  --window-bg-color: {bg}; --window-fg-color: {ink};
  --view-bg-color: {bg}; --view-fg-color: {ink};
  --headerbar-bg-color: {head}; --headerbar-fg-color: {title_ink};
  --headerbar-backdrop-color: {head};
  --sidebar-bg-color: {side}; --sidebar-fg-color: {ink};
  --sidebar-backdrop-color: {side};
  --accent-bg-color: {accent}; --accent-fg-color: {contrast};
}}
""" if variables else ''
    surfaces = f"""
/* RTD Look: {look['id']} */
@define-color accent_bg_color {accent};
@define-color accent_fg_color {contrast};
@define-color theme_selected_bg_color {accent};
@define-color theme_selected_fg_color {contrast};
@define-color sidebar_bg_color {side};
@define-color sidebar_fg_color {ink};
@define-color sidebar_backdrop_color {side};
@define-color headerbar_bg_color {head};
@define-color headerbar_fg_color {title_ink};
@define-color view_bg_color {bg};
@define-color view_fg_color {ink};
@define-color window_bg_color {bg};
@define-color window_fg_color {ink};
{modern}
window.background.nautilus-window,
window.background.nautilus-window .content-pane,
window.background.nautilus-window .content-pane toolbarview,
window.background.nautilus-window .content-pane .view,
window.background.nautilus-window .content-pane scrolledwindow {{
  background: {bg}; color: {ink};
}}
window.background .sidebar-pane,
window.background .sidebar-pane toolbarview > scrolledwindow,
window.background .sidebar-pane toolbarview > placessidebar > scrolledwindow,
window.background .sidebar-pane toolbarview > stacksidebar.sidebar > scrolledwindow,
window.background .sidebar-pane .navigation-sidebar,
window.background.nautilus-window .sidebar-pane scrolledwindow {{
  background: {side}; color: {ink}; box-shadow: none; border-radius: 0;
}}
window.background .sidebar-pane .navigation-sidebar > row,
window.background.nautilus-window .sidebar-pane row {{
  color: {ink}; background: transparent;
}}
window.background.nautilus-window .sidebar-pane row:hover {{
  background: alpha({ink}, .08);
}}
window.background.nautilus-window .sidebar-pane placessidebar .navigation-sidebar > row label.sidebar-label,
window.background.nautilus-window .sidebar-pane placessidebar .navigation-sidebar > row image.sidebar-icon,
window.background.nautilus-window .sidebar-pane .navigation-sidebar > row label,
window.background.nautilus-window .sidebar-pane .navigation-sidebar > row image {{
  color: {ink};
}}
window.background.nautilus-window .sidebar-pane placessidebar .navigation-sidebar > row:selected,
window.background.nautilus-window .sidebar-pane row:selected {{
  background: alpha({accent}, .28); color: {ink}; border-radius: 8px;
}}
window.background.nautilus-window headerbar,
window.background.nautilus-window toolbarview > .top-bar {{
  background: {head}; color: {title_ink}; box-shadow: none;
}}
window.background.nautilus-window headerbar button:not(.suggested-action):not(.destructive-action) {{
  color: {title_ink};
}}
window.background.nautilus-window .content-pane gridview > child:selected,
window.background.nautilus-window .content-pane listview > row:selected {{
  background: {accent}; color: {contrast};
}}

"""
    if style == 'mac':
        # Keep WhiteSur's own traffic lights on the left.
        return surfaces
    if style in ('classic', 'win10'):
        classic = style == 'classic'
        face = side if classic else 'transparent'
        border = f'2px outset {side}' if classic else '0'
        return surfaces + f"""
window.background.nautilus-window headerbar button.image-button:not(.suggested-action):not(.destructive-action) {{
  color: {ink}; background-color: {face}; border-radius: 0;
}}
{controls}, {controls} > image {{
  background: none; color: {ink}; opacity: 1;
  box-shadow: none; border: 0; border-radius: 0;
  margin: 0; padding: 0; -gtk-icon-filter: none;
  -gtk-icon-size: {'14px' if classic else '16px'};
}}
{controls} {{
  background: {face}; border: {border};
  min-width: {'18px' if classic else '40px'}; min-height: {'16px' if classic else '30px'};
}}
{controls}:hover {{ background: alpha({ink}, .15); }}
{controls}.close:hover {{ background: #c42b1c; }}
{controls}.close:hover > image {{ color: white; }}
"""
    return surfaces + f"""
/* Several themes hide the real glyph and paint a bitmap on its parent.
   Restore the symbolic controls as a unit, including focus/backdrop states. */
{controls},
{controls} > image {{
  background: none; border: 0; box-shadow: none; color: {ink};
  min-width: 16px; min-height: 16px; padding: 0; margin: 0;
  opacity: 1; -gtk-icon-size: 16px; -gtk-icon-transform: none;
}}
{controls} {{
  min-width: 26px; min-height: 26px; margin: 0 3px; border-radius: 50%;
}}
{controls}.close {{
  background: alpha({ink}, .12);
}}
{controls}:hover {{
  background: alpha({ink}, .22);
}}
{controls}:active {{
  background: alpha({ink}, .32);
}}
"""


def live_palette(text, scheme, accent):
    """Follow separate GNOME preference changes without rewriting a saved Look."""
    match = re.search(r'/\* RTD Look: ([a-z0-9-]+)-(dark|light) \*/', text)
    if not match or not scheme:
        return ''
    family, initial = match.groups()
    mode = 'dark' if scheme == 'prefer-dark' else 'light'
    color = re.search(r'@define-color accent_bg_color (#[0-9a-fA-F]{6});', text[match.end():])
    if not color:
        return ''
    original = color[1]
    selected = COLORS[ACCENTS.index(accent)] if accent in ACCENTS else original
    layout = family in ('win10', 'classic', 'mac')
    if layout and accent == 'blue':
        selected = original  # Preserve the specific blue used by each OS.
    if mode == initial and selected == original:
        return ''
    look = dict(id=f'{family}-{mode}', mode=mode, color=selected)
    if layout:
        look['layout'] = 'dock' if family == 'mac' else 'panel'
    overlay = look_css(look)
    # A Plus! wash must remain above the changed base surfaces.
    if PLUS_START in text and PLUS_END in text:
        overlay += text.partition(PLUS_START)[2].partition(PLUS_END)[0]
    return overlay
