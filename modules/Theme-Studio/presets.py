"""Apply desktop layouts or Plus! palettes without replacing system theme files.

Use rtd-theme-studio apply-plus jazz --colors-only for reversible GTK colors,
--classic-colors with artwork, or apply-os win10-dark for a layout change.
Requires Python 3, GTK and GNOME; user-local assets persist after Undo.
Extension installation asks before changes; use --noninteractive for automation.
"""
from pathlib import Path
import re
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ROOT = BASE if (BASE / 'plus-themes.sh').is_file() else BASE / 'themes'
MEDIA = HERE / 'Media_files'
CLASSIC_DARK = 'RTD-Classic-Dark'

# Label, nearest GNOME accent, and exact highlight for GTK selections and folders.
PALETTES = {
    'architecture': ('Architecture', 'blue', '#365eac'),
    'cathy': ('Cathy', 'pink', '#cb4076'),
    'cityscape': ('Cityscape', 'purple', '#664db2'),
    'corbis': ('Corbis Photography', 'yellow', '#bb7c0e'),
    'doonesbury': ('Doonesbury', 'green', '#697639'),
    'falling-leaves': ('Falling Leaves', 'orange', '#c34a12'),
    'fashion': ('Fashion', 'pink', '#b0265b'),
    'foxtrot': ('FoxTrot', 'yellow', '#d99900'),
    'garfield': ('Garfield', 'orange', '#ed7c05'),
    'geometry': ('Geometry', 'blue', '#2f4db9'),
    'horror': ('Horror Channel', 'slate', '#426471'),
    'jazz': ('Jazz', 'teal', '#167e84'),
    'peanuts': ('Peanuts', 'yellow', '#ca8d0b'),
    'photodisc': ('PhotoDisc', 'orange', '#ae572c'),
    'rock-n-roll': ('Rock ’n’ Roll', 'red', '#ce192e'),
    'science-fiction': ('Science Fiction', 'purple', '#8248a7'),
    'windows-98': ('Windows 98', 'blue', '#1768c4'),
    'world-traveler': ('World Traveler', 'teal', '#157468'),
}


# Original Plus! 98 Control Panel colors, in background/foreground pairs.
# See REFERENCES.md for source names and the Garfield separator correction.
WINDOW_ROLES = ('title', 'inactive', 'face', 'view', 'menu', 'selection', 'tooltip')
WINDOW_COLORS = {
    'architecture': '683800 ffffff 004800 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 b87000 ffffff ffffe1 000000',
    'cathy': '800080 ffffff 000000 a0a0a8 c0c0c0 000000 fff8f0 000000 c0c0c0 000000 800080 ffffff ffffe1 000000',
    'cityscape': '000098 ffffff 100048 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 5878f0 ffffff ffffe1 000000',
    'corbis': '000000 ffffff 808080 c0c0c0 c0c0c0 000000 ffffff 000000 c0c0c0 000000 000000 ffffff ffffe1 000000',
    'doonesbury': 'ffff00 800000 800000 ffff00 9098a0 000000 ffffff 800000 9098a0 000000 000000 ffffff 000080 ffffff',
    'falling-leaves': '982820 ffffff e86800 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 982820 ffffff ffffe1 000000',
    'fashion': '703030 ffffff 505078 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 c8a898 ffffff ffffe1 000000',
    'foxtrot': 'ffff00 000080 000000 c8d0d0 9098a0 000000 ffffff 000000 9098a0 000000 000080 ffff00 000080 ffffff',
    'garfield': 'ff9900 ffffff ffd080 c0c0c0 c0c0c0 000000 ffffff 000000 c0c0c0 000000 a8c8f0 ffffff ffffe1 000000',
    'geometry': '000068 ffffff 000000 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 d0b818 ffffff ffffe1 000000',
    'horror': '481070 ffffff 504c38 808080 98a870 000000 ffffff 000000 98a870 000000 505040 ffffff ffffe1 000000',
    'jazz': '800000 ffffff 303030 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 8088a0 ffffff ffffe1 000000',
    'peanuts': '008000 00ff00 a0a0a8 c0e0c0 c0c0c0 000080 c0e0c0 000000 ffff00 ff0000 fff8f0 000000 ffffe1 000000',
    'photodisc': 'c8a77b ffffff 817056 000000 b4a58f 000000 ffffff 000000 b4a58f 000000 c8a77b ffffff ffffe1 000000',
    'rock-n-roll': '000080 ffffff d00000 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 b01070 ffffff ffffe1 000000',
    'science-fiction': 'e04800 ffffff 780040 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 f0b828 ffffff ffffe1 000000',
    'windows-98': '104870 ffffff 004000 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 e08018 ffffff ffffe1 000000',
    'world-traveler': '480058 ffffff 003870 ffffff c0c0c0 000000 ffffff 000000 c0c0c0 000000 7850e0 ffffff ffffe1 000000',
}


def window_palette(key):
    """Use one set of contrast-checked pairs for the cards and both GTK versions."""
    from gtk4_styles import palette_ink
    colors = WINDOW_COLORS[key].split()
    if len(colors) != 2 * len(WINDOW_ROLES):
        raise ValueError(f'Incomplete Plus! color table: {key}')
    pairs = {}
    for role, bg, fg in zip(WINDOW_ROLES, colors[::2], colors[1::2]):
        pairs[role] = ('#' + bg, palette_ink('#' + bg, '#' + fg))
    return pairs


def plus_themes():
    return [dict(id=key, name=name, accent=accent, color=color,
                 wallpaper=str(MEDIA / 'plus98' / (key + '.jpg')))
            for key, (name, accent, color) in PALETTES.items()]


def os_looks():
    result = []
    for mode in ('light', 'dark'):
        dark = mode == 'dark'
        for family, label, theme, icons, wallpaper, accent, color in (
            ('classic', 'Windows 95 Classic', CLASSIC_DARK if dark else 'Windows-95', 'Chicago95',
             MEDIA / f'classic-{mode}.svg', 'blue', '#183a92' if dark else '#000080'),
            ('win10', 'Windows 10', 'Windows-10-Dark' if dark else 'Windows-10', 'Windows-10-Icons',
             ROOT / 'wallpaper/Redmond.png', 'blue', '#0078d4'),
            ('mac', 'Mac', 'WhiteSur-' + mode.title(), 'WhiteSur-' + mode,
             ROOT / 'wallpaper' / ('MojaveNight.jpg' if dark else 'MojaveDay.jpg'), 'blue', '#1676ea'),
        ):
            result.append(dict(id=f'{family}-{mode}', name=f'{label} · {mode.title()}', mode=mode,
                               gtk=theme, shell=theme, icons=icons, accent=accent, color=color,
                               layout='dock' if family == 'mac' else 'panel', wallpaper=str(wallpaper)))
    return result


def dark_classic(studio, library):
    """Derive a dark variant from verified B00merang data, not a local user's CSS."""
    if CLASSIC_DARK in studio.installed()['gtk']:
        return
    from theme_archives import deploy
    filename, member = library.catalog['gtk']['Windows-95']
    colors = {'#000000': '#f5f5f5', '#ffffff': '#232529', '#c0c0c0': '#373b40',
              '#ececec': '#61666c', '#7d7d7d': '#191a1c', '#606060': '#adb2b8',
              '#303030': '#d6d6d6', '#000080': '#183a92', '#9a9a9a': '#565a61'}
    studio.data.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=studio.data) as tmp:
        source = library.unpack(filename, Path(tmp)) / member
        for relative in ('gtk-3.0/gtk.css', 'gtk-4.0/gtk.css', 'gnome-shell/gnome-shell.css'):
            path = source / relative
            css = re.sub(r'#[\da-fA-F]{6}\b', lambda m: colors.get(m[0].lower(), m[0]), path.read_text())
            css = css.replace('rgba(192, 192, 192,', 'rgba(55, 59, 64,')
            css += '\n' + ('#panel, .popup-menu-content' if relative.startswith('gnome-shell') else
                            'headerbar, window headerbar:not(.titlebar) .title, window headerbar label.title, selection, row:selected') + ' { color: #ffffff; }\n'
            path.write_text(css)
        deploy(source, studio.safe(studio.data / 'themes' / CLASSIC_DARK), 'gtk-3.0/gtk.css')


def prepare_os(studio, item):
    if item['layout'] == 'dock':
        for kind, family in [('gtk', 'whitesur'), ('icons', 'whitesur-icons')]:
            if item[kind] not in studio.installed()[kind]:
                studio.install(family)
    else:
        from theme_archives import Library
        library = Library(engine=studio)
        if item['gtk'] == CLASSIC_DARK:
            dark_classic(studio, library)
        library.prepare(item)


def pointer(studio, dark, mac=False, accent=None):
    installed = studio.installed()['cursor']
    preferred = ['WhiteSur-cursors', 'McMojave-cursors'] if mac else []
    if accent:
        preferred.extend(n for n in sorted(installed) if accent in re.split(r'[-_ ]', n.lower()))
        if accent == 'red':
            preferred.append('redglass')
    preferred += (['Bibata-Modern-Ice', 'DMZ-White', 'Adwaita'] if dark else
                  ['Bibata-Modern-Classic', 'DMZ-Black', 'Yaru', 'Adwaita'])
    return next((name for name in preferred if name in installed and
                 (Path(installed[name]) / 'cursors/left_ptr').is_file()), None)


def palette_shell(studio, item, palette=None):
    """Layer palette highlights on the stock Shell via User Themes."""
    name = ('RTD-Plus-98-' if palette else 'RTD-Plus-') + item['id']
    folder = studio.safe(studio.data / 'themes' / name)
    from gtk4_styles import palette_ink
    color = item['color']
    panel = '#' + ''.join(f'{24 + int(color[n:n+2], 16) // 4:02x}' for n in (1, 3, 5))
    panel_text, ink = 'white', palette_ink(color)
    if palette:
        panel, panel_text = palette['title']
        color, ink = palette['selection']
    css = f"""/* RTD Plus! */
#panel, .popup-menu-content, .quick-settings {{
  background-color: {panel}; color: {panel_text};
  border-bottom: 3px solid {color};
}}
#panel .panel-button:hover, #panel .panel-button:active,
.popup-menu-item:active, .popup-menu-item:checked, .quick-toggle:checked {{
  background-color: {color}; color: {ink};
}}
"""
    if palette:
        menu, text = palette['menu']
        css += f"""#panel .panel-button {{ color: {panel_text}; }}
.popup-menu-content, .quick-settings {{ background-color: {menu}; color: {text}; }}
"""
    if folder.exists() or folder.is_symlink():
        path = folder / 'gnome-shell/gnome-shell.css'
        if folder.is_symlink() or not path.is_file() or path.read_text() != css:
            raise ValueError(f'Cannot replace existing Shell theme: {folder}')
    else:
        folder.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            stage = Path(tmp) / name / 'gnome-shell'
            stage.mkdir(parents=True)
            (stage / 'gnome-shell.css').write_text(css)
            stage.parent.rename(folder)
    return name


def apply(studio, group, key, *, tint_shell=False, colors='accent'):
    from gtk4_styles import plus_css
    from studio import INTERFACE, StudioError
    items = os_looks() if group == 'os' else plus_themes()
    item = next((entry for entry in items if entry['id'] == key), None)
    if not item or group not in ('os', 'plus'):
        raise StudioError(f'Unknown {group} preset: {key}')
    if colors not in ('accent', 'classic', 'only') or (group != 'plus' and colors != 'accent'):
        raise StudioError('Choose a supported Plus! color option.')
    if colors == 'only':
        if tint_shell:
            raise StudioError('Colors only leaves the Shell theme unchanged.')
        return studio.transaction([], plus_style=plus_css(item['color'], window_palette(key)))
    if not Path(item['wallpaper']).is_file():
        raise StudioError('Missing wallpaper. Restore the RTD Themes files and retry.')
    native = studio.settings.has(INTERFACE, 'accent-color')
    values = dict(wallpaper=item['wallpaper'], accent=item['accent'] if native else None)
    if group == 'os':
        prepare_os(studio, item)
        values.update({k: item[k] for k in ('gtk', 'shell', 'icons', 'mode', 'layout')})
        values['cursor'] = pointer(studio, item['mode'] == 'dark', item['layout'] == 'dock')
        values['desktop_style'] = key.split('-')[0]
    else:
        values['icons'] = palette_icons(studio, item)
        values['cursor'] = pointer(studio, key in ('cityscape', 'corbis', 'jazz', 'horror',
                                                  'photodisc', 'rock-n-roll', 'science-fiction'), accent=item['accent'])
        palette = window_palette(key) if colors == 'classic' else None
        values['plus_style'] = plus_css(item['color'], palette)
        if tint_shell:
            values['shell'] = palette_shell(studio, item, palette)
    result = studio.apply(complete=group == 'os', **values)
    if not native:
        result += ' This GNOME version has no native accent setting.'
    if not values['cursor']:
        result += (' Using the default pointer.' if group == 'os' else ' No matching cursor installed; kept your pointer.')
    return result


# Each Plus! theme supplies a small freedesktop icon theme. The base set
# supplies application logos and symbolic icons rather than recoloring them.
BADGES = {
    'folder': '',
    'folder-documents': 'M23 27h17v18H23z M27 32h9m-9 5h9m-9 4h6',
    'folder-download': 'M32 26v14m-6-6 6 6 6-6m-15 10h18',
    'folder-music': 'M28 42V29l12-3v13m-12-1c-10-2-10 9 0 4m12-7c-10-2-10 9 0 4',
    'folder-pictures': 'M21 27h22v18H21z M21 41l7-7 6 6 4-4 5 5 M37 31h1',
    'folder-videos': 'M21 29h14v14H21z M35 34l8-5v14l-8-5',
    'folder-publicshare': 'M23 31h18v13H23z M27 31v-5h10v5 M23 36h18',
    'folder-templates': 'M23 27h18v17H23z M29 27v17m0-10h12',
    'folder-desktop': 'M21 27h22v13H21z M32 40v5m-6 0h12',
    'user-home': 'M21 35l11-9 11 9m-19-2v12h16V33m-10 12v-7h4v7',
    'folder-remote': 'M22 35h20m-10-10a10 10 0 1 1 0 20a10 10 0 1 1 0-20m0 0q-10 10 0 20q10-10 0-20',
    'folder-open': 'M23 36h18m-6-6 6 6-6 6',
}


def palette_icons(studio, item):
    name = 'RTD-Plus-' + item['id']
    target = studio.safe(studio.data / 'icons' / name)
    if (target / 'index.theme').is_file() and (target / 'places/folder.svg').is_file():
        return name
    if target.exists() or target.is_symlink():
        raise ValueError(f'Cannot replace existing icon folder: {target}. Move it aside and retry.')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / name
        places = stage / 'places'
        places.mkdir(parents=True)
        (stage / 'index.theme').write_text(
            f'[Icon Theme]\nName={name}\nInherits=Yaru-{item["accent"]},Yaru,Adwaita,hicolor\n'
            'Directories=places\n\n[places]\nType=Scalable\nSize=64\nMinSize=16\nMaxSize=512\nContext=Places\n')
        for icon, badge in BADGES.items():
            (places / (icon + '.svg')).write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">
<rect x="4" y="13" width="56" height="42" rx="5" fill="{item['color']}"/>
<path d="M4 23V13Q4 8 9 8H23L31 16H57V28Z" fill="{item['color']}"/>
<rect x="8" y="17" width="48" height="30" rx="3" fill="#fff" opacity=".8"/>
<rect x="4" y="21" width="56" height="34" rx="5" fill="{item['color']}"/>
<path d="M4 27Q4 21 9 21H55Q60 21 60 27V49H4Z" fill="white" opacity=".11"/>
<path d="{badge}" fill="none" stroke="#151523" stroke-opacity=".65" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>''')
        for alias in ('inode-directory', 'system-file-manager', 'org.gnome.Nautilus'):
            shutil.copyfile(places / 'folder.svg', places / (alias + '.svg'))
        # Desktop Icons NG, Files and the file chooser also ask for these.
        trash = '<path d="M13 18H51L46 56H18Z M9 10H55V16H9Z M24 5H40V10H24Z"/>'
        for icon, shape in {
            'computer': '<rect x="4" y="7" width="56" height="40" rx="4"/>'
                        '<path d="M26 46H38V53H49V57H15V53H26Z"/>'
                        '<rect x="9" y="12" width="46" height="29" fill="#19203a"/>'
                        '<path d="M10 40L23 22L33 33L38 27L54 40Z"/>',
            'user-trash': trash + '<path d="M24 25L26 48M32 25V48M40 25L38 48" stroke="white" stroke-width="3"/>',
            'user-trash-full': trash + '<path d="M23 41L32 26L41 41Z" stroke="white" stroke-width="3" fill="none"/>',
            'network-workgroup': '<rect x="19" y="4" width="26" height="20" rx="3"/>'
                                 '<rect x="3" y="39" width="26" height="20" rx="3"/>'
                                 '<rect x="35" y="39" width="26" height="20" rx="3"/>'
                                 '<path d="M30 22H34V30H50V41H46V34H18V41H14V30H30Z"/>',
        }.items():
            (places / (icon + '.svg')).write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" fill="{item["color"]}">{shape}</svg>')
        stage.rename(target)
    return name
