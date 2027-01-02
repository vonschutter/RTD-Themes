#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  presets.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Apply desktop layouts or Plus! palettes without replacing system theme files.
#:: Value:        Keep layout choices independent of color choices.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     GNOME Shell Themes → Floating top panel → Apply on a theme card.
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Apply desktop layouts or Plus! palettes without replacing system theme files.

Use rtd-theme-studio apply-plus jazz --tint-only for a soft, reversible window tint,
--tint with artwork, or apply-os win10-dark for a layout change.
Windows OS looks publish matching taskbar and Apps menu CSS in the user theme directory.
Full Plus! and OS presets include GNOME sounds and login; --no-sounds preserves audio.
Plus! tints bundled Win11 folder and file-manager artwork and inherits app logos.
Full Looks such as apply-look lagoon-light share their folder vectors with
the gallery and inherit other icons from the selected family.
Use install win11 --profile all-colors to prepare every folder palette. A checkout can install its verified
Win11 archive locally; a missing archive reader may require approval.
Requires Python 3, GTK and GNOME; user-local assets persist after Undo.
Extension installation asks before changes; use --noninteractive for automation.
"""
from pathlib import Path
import re
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MEDIA = HERE / 'Media_files'
CLASSIC_DARK = 'RTD-Classic-Dark'

# Label, GNOME accent, folder color, and a single Plus! 98-inspired hue.
# Only a translucent wash of the last color reaches the current GTK surfaces.
PALETTES = {
    'architecture': ('Architecture', 'blue', '#365eac', '#905022'),
    'avengers': ('Avengers', 'red', '#ac3841', '#843746'),
    'cathy': ('Cathy', 'pink', '#cb4076', '#aa3382'),
    'cityscape': ('Cityscape', 'purple', '#664db2', '#394bb8'),
    'corbis': ('Corbis Photography', 'yellow', '#bb7c0e', '#917650'),
    'doonesbury': ('Doonesbury', 'green', '#697639', '#938439'),
    'falling-leaves': ('Falling Leaves', 'orange', '#c34a12', '#b64121'),
    'fashion': ('Fashion', 'pink', '#b0265b', '#a74257'),
    'foxtrot': ('FoxTrot', 'yellow', '#d99900', '#bc8819'),
    'garfield': ('Garfield', 'orange', '#ed7c05', '#d96a0d'),
    'geometry': ('Geometry', 'blue', '#2f4db9', '#3535ac'),
    'horror': ('Horror Channel', 'slate', '#426471', '#70319a'),
    'jazz': ('Jazz', 'teal', '#167e84', '#941639'),
    'peanuts': ('Peanuts', 'yellow', '#ca8d0b', '#288143'),
    'photodisc': ('PhotoDisc', 'orange', '#ae572c', '#ae7949'),
    'rock-n-roll': ('Rock ’n’ Roll', 'red', '#ce192e', '#a3315b'),
    'science-fiction': ('Science Fiction', 'purple', '#8248a7', '#c2541b'),
    'windows-98': ('Windows 98', 'blue', '#1768c4', '#196ca5'),
    'world-traveler': ('World Traveler', 'teal', '#157468', '#157468'),
}


# These are RTD pairings, not claims about the original retail combinations.
# Keep the visual IDs independent of the audio IDs so they can be overridden.
PLUS_SOUNDS = {
    'architecture': 'leonardo-da-vinci', 'avengers': 'robotz',
    'cathy': 'utopia', 'cityscape': 'the-golden-era', 'corbis': 'underwater',
    'doonesbury': 'sports', 'falling-leaves': 'nature', 'fashion': 'the-golden-era',
    'foxtrot': 'dangerous-creatures', 'garfield': 'jungle', 'geometry': 'science',
    'horror': 'mystery', 'jazz': 'musica', 'peanuts': 'baseball',
    'photodisc': 'inside-your-computer', 'rock-n-roll': 'the-60s-usa',
    'science-fiction': 'space', 'windows-98': 'windows-98', 'world-traveler': 'travel',
}
OS_SOUNDS = {'classic': 'win95', 'win10': 'win10', 'mac': 'utopia'}


def plus_themes():
    """Enumerate the available Plus! palettes."""
    from theme_archives import media_directory
    pictures = media_directory('wallpaper/Plus98.zip')
    return [dict(id=key, name=name, accent=accent, color=color, tint=tint,
                 sounds=PLUS_SOUNDS[key], wallpaper=str(pictures / (key + '.jpg')))
            for key, (name, accent, color, tint) in PALETTES.items()]


def os_looks():
    """List the supported operating system layouts."""
    from theme_archives import media_directory
    classic = media_directory('wallpaper/Classic.zip')
    from wallpapers import rtd_directory
    pictures = rtd_directory()
    result = []

    for mode in ('light', 'dark'):
        dark = mode == 'dark'

        for family, label, theme, icons, wallpaper, accent, color in (
            ('classic', 'Windows 95 Classic', CLASSIC_DARK if dark else 'Windows-95', 'Chicago95',
             classic / f'classic-{mode}.svg', 'blue', '#183a92' if dark else '#000080'),
            ('win10', 'Windows 10', 'Windows-10-Dark' if dark else 'Windows-10', 'Windows-10-Icons',
             pictures / 'Redmond.png', 'blue', '#0078d4'),
            ('mac', 'Mac', 'WhiteSur-' + mode.title(), 'WhiteSur-' + mode,
             pictures / ('MojaveNight.jpg' if dark else 'MojaveDay.jpg'), 'blue', '#1676ea'),
        ):
            result.append(dict(id=f'{family}-{mode}', name=f'{label} · {mode.title()}', mode=mode,
                               gtk=theme, shell=theme, icons=icons, accent=accent, color=color, sounds=OS_SOUNDS[family],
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
    """Prepare the assets for the requested layout."""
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
    """Resolve the pointer theme for this preset."""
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


def palette_shell(studio, item, tinted=False):
    """Optional Shell styling remains separate from GTK tint-only mode."""
    from gtk4_styles import palette_ink, tint_sample
    name = ('RTD-Plus-Tint-' if tinted else 'RTD-Plus-') + item['id']
    color = item['color']
    if tinted:
        panel = tint_sample('#27272b', item['tint'])
        # Keep older generated copies valid for Undo after a tint change.
        name += '-' + panel[1:]
        css = f"""/* RTD Plus! tint */
#panel, .popup-menu-content, .quick-settings {{
  background-color: {panel}; color: white;
}}
"""
    else:
        # Keep the older opt-in accent extension compatible with installed copies.
        panel = '#' + ''.join(f'{24 + int(color[n:n+2], 16) // 4:02x}' for n in (1, 3, 5))
        css = f"""/* RTD Plus! */
#panel, .popup-menu-content, .quick-settings {{
  background-color: {panel}; color: white;
  border-bottom: 3px solid {color};
}}
#panel .panel-button:hover, #panel .panel-button:active,
.popup-menu-item:active, .popup-menu-item:checked, .quick-toggle:checked {{
  background-color: {color}; color: {palette_ink(color)};
}}
"""
    return publish_shell(studio, name, css)


def windows_shell(studio, item):
    """Style current GNOME actors rather than relying on the old GNOME 3 Shell ports.

    Dash to Panel sets the background and task titles inline, while Apps Menu
    puts its two lists in a separate popup. Give both the same contrast pair.
    """
    import hashlib
    from gnome_extensions import panel_colors

    classic = item['id'].startswith('classic-')
    dark = item['mode'] == 'dark'
    paper, ink, muted = panel_colors('classic' if classic else 'win10', item['mode'])
    selected = item['color'] if classic else '#005da6'
    high, low = ('#747980', '#15171a') if dark else ('#ffffff', '#555555')
    raised = (f'border: 2px solid {low}; border-top-color: {high}; border-left-color: {high};'
              if classic else 'border: none;')
    inset = (f'border: 2px solid {high}; border-top-color: {low}; border-left-color: {low};'
             if classic else 'border: none;')
    hover = ('#464b52' if dark else '#dddddd') if classic else ('#424242' if dark else '#d3d3d3')
    css = f"""/* RTD OS Look: {item['id']} */
#panel, .dashtopanelMainPanel {{
  background-color: {paper}; color: {ink}; border-radius: 0;
  box-shadow: none; margin: 0; padding: 0;
}}
#panel .panel-button, #panel .panel-button StLabel, #panel .panel-button .clock,
#panel .panel-button StIcon, #panel .panel-button .system-status-icon,
.dashtopanelMainPanel .panel-button, .dashtopanelMainPanel .panel-button StLabel,
.dashtopanelMainPanel .panel-button StIcon, .dashtopanelMainPanel .show-apps .overview-icon,
#dashtopanelScrollview .overview-tile .overview-label {{
  color: {ink}; text-shadow: none; icon-shadow: none;
}}
#panel .panel-button, #panel .panel-button .clock, #panel .panel-button .system-status-icon,
.dashtopanelMainPanel .show-apps, #dashtopanelScrollview .overview-tile .dtp-container {{
  border-radius: 0; background-color: transparent; box-shadow: none;
}}
#panel .panel-button:hover, #panel .panel-button:active, #panel .panel-button:checked,
.dashtopanelMainPanel .show-apps:hover, #dashtopanelScrollview .overview-tile:hover .dtp-container {{
  background-color: {hover}; color: {ink};
}}
#panel #panelApplications, #panelApplications.panel-button {{
  font-weight: bold; color: {ink}; padding: 0 8px; {raised}
}}
#panel #panelApplications:active, #panel #panelApplications:checked {{ {inset} }}
.popup-menu .popup-menu-content, .popup-menu-content, .quick-settings {{
  background-color: {paper}; color: {ink}; border-radius: 0; padding: 5px;
  {raised} box-shadow: 2px 3px 6px rgba(0,0,0,0.28);
}}
.popup-menu .popup-menu-item, .popup-menu .vfade .popup-menu-item,
.popup-menu .apps-menu .popup-menu-item {{
  color: {ink}; background-color: transparent; border-radius: 0;
  padding: 6px 10px; spacing: 8px; text-shadow: none;
}}
.popup-menu .apps-menu {{
  background-color: {paper}; color: {ink}; border-left: 1px solid {low};
}}
.popup-menu .popup-menu-item:insensitive {{ color: {muted}; }}
.popup-menu .popup-menu-item:focus, .popup-menu .popup-menu-item:hover,
.popup-menu .popup-menu-item:active, .popup-menu .popup-menu-item:checked,
.popup-menu .popup-menu-item.selected, .popup-menu .vfade .popup-menu-item:active,
.popup-menu .vfade .popup-menu-item:hover, .popup-menu .vfade .popup-menu-item:focus,
.popup-menu .vfade .popup-menu-item.selected, .quick-toggle:checked {{
  background-color: {selected}; color: white; border-radius: 0;
}}
.quick-toggle, .quick-settings .icon-button {{
  color: {ink}; background-color: {hover}; border-radius: 0;
}}
.quick-settings .quick-toggle:checked, .quick-settings .quick-toggle:checked:hover {{
  background-color: {selected}; color: white;
}}
"""
    if classic:
        css += f"""
.dashtopanelMainPanel .show-apps, #dashtopanelScrollview .overview-tile .dtp-container {{
  {raised} margin: 2px 1px;
}}
#dashtopanelScrollview .overview-tile:active .dtp-container,
#dashtopanelScrollview .overview-tile.focused .dtp-container,
#panel .clock-display .clock {{
  {inset} background-color: {hover}; color: {ink};
}}
"""
    # Never mutate a theme referenced by an earlier Undo entry or a saved look.
    digest = hashlib.sha256(css.encode()).hexdigest()[:10]
    return publish_shell(studio, f"RTD-OS-{item['id']}-{digest}", css)


def panel_variant(source, floating, transparent):
    """Import the vendor CSS in place so its relative images keep working.

    Content-addressed variants never overwrite an installed theme or an Undo
    target. An empty source layers just the requested rules on Shell defaults.
    """
    import hashlib
    css = ''
    if source:
        path = Path(source)
        if path.is_dir():
            path /= 'gnome-shell/gnome-shell.css'
        css = f'@import url("{path.as_uri()}");\n'
    css += '#panel {\n'
    if floating:
        css += '  margin: 6px 12px 0;\n  border-radius: 14px;\n  padding: 0 8px;\n'
    if transparent:
        css += ('  background-color: transparent;\n  background-image: none;\n'
                '  background-gradient-direction: none;\n  border-color: transparent;\n  box-shadow: none;\n')
    css += '}\n'
    digest = hashlib.sha256(css.encode()).hexdigest()[:16]
    return f'RTD-Panel-{int(floating)}{int(transparent)}-{digest}', css


def panel_selection(current, entries):
    """Recover the original card and switches without nesting generated imports."""
    match = re.fullmatch(r'RTD-Panel-([01])([01])-[0-9a-f]{16}', current)
    if match:
        flags = (match[1] == '1', match[2] == '1')

        for name, source in [('', ''), *entries.items()]:
            if panel_variant(source, *flags)[0] == current:
                return name, *flags

    return current, False, False


def apply_panel(studio, name, floating, transparent):
    """Use Studio's normal extension preflight, settings transaction and Undo."""
    if floating or transparent:
        source = studio.installed()['shell'][name] if name else ''
        name = publish_shell(studio, *panel_variant(source, floating, transparent))
    return studio.apply(shell=name)


def publish_shell(studio, name, css):
    """Publish immutable, user-local Shell data without editing a vendor installation."""
    folder = studio.safe(studio.data / 'themes' / name)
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


PLUS_PARTS = {
    'icons': 'Icons', 'tint': 'Window tint', 'wallpaper': 'Wallpaper',
    'accent': 'Accent', 'cursor': 'Pointer', 'shell': 'Shell tint', 'sounds': 'Sound theme',
}


def apply(studio, group, key, *, tint_shell=False, colors='accent', parts=None, sounds=None):
    """Translate legacy Plus! combinations and independent controls to one write set."""
    from gtk4_styles import plus_css
    from studio import INTERFACE, StudioError
    items = os_looks() if group == 'os' else plus_themes()
    item = next((entry for entry in items if entry['id'] == key), None)
    if not item or group not in ('os', 'plus'):
        raise StudioError(f'Unknown {group} preset: {key}')
    if colors not in ('accent', 'tint', 'only', 'classic') or (group != 'plus' and colors != 'accent'):
        raise StudioError('Choose a supported Plus! color option.')
    if parts is not None and (group != 'plus' or not parts or not set(parts) <= PLUS_PARTS.keys()):
        raise StudioError('Choose at least one supported Plus! option.')
    legacy = group == 'plus' and parts is None
    if legacy:
        if colors == 'only' and tint_shell:
            raise StudioError('Window tint only leaves the Shell theme unchanged.')
        parts = {'tint'} if colors == 'only' else {'wallpaper', 'icons', 'accent', 'cursor', 'sounds'}
        if colors in ('classic', 'tint'):
            parts.add('tint')
        if tint_shell:
            parts.add('shell')
    if colors == 'only' and sounds:
        raise StudioError('Window tint only leaves sounds unchanged.')
    include_audio = group == 'os' or 'sounds' in parts
    if sounds is False:
        include_audio = False
    if parts == {'tint'} and not sounds:
        return studio.transaction([], plus_style=plus_css(item['color'], item['tint']),
                                  success='Window tint applied. Reopen apps to see it; your GTK theme is unchanged.')

    values = {}
    if include_audio or sounds:
        values.update(sounds=sounds or item['sounds'], login=True)
    elif group == 'os':
        values['sounds'] = False  # Explicit opt-out, not an unpaired look.
    notices = []
    if group == 'os' or 'wallpaper' in parts:
        if not Path(item['wallpaper']).is_file():
            raise StudioError('Missing wallpaper. Restore the RTD Themes files and retry.')
        values['wallpaper'] = item['wallpaper']
    if group == 'os' or 'accent' in parts:
        if studio.settings.has(INTERFACE, 'accent-color'):
            values['accent'] = item['accent']
        else:
            notices.append('This GNOME version has no native accent setting.')
    if group == 'os':
        prepare_os(studio, item)
        values.update({k: item[k] for k in ('gtk', 'shell', 'icons', 'mode', 'layout')})
        values['cursor'] = pointer(studio, item['mode'] == 'dark', item['layout'] == 'dock')
        values['desktop_style'] = key.split('-')[0]
        if item['layout'] == 'panel':
            values['shell'] = windows_shell(studio, item)
        values['look'] = item
        if not values['cursor']:
            notices.append('Using the default pointer.')
    else:
        if 'icons' in parts:
            values['icons'] = palette_icons(studio, item)
        if 'cursor' in parts:
            cursor = pointer(studio, key in ('cityscape', 'corbis', 'jazz', 'horror',
                                            'photodisc', 'rock-n-roll', 'science-fiction'), accent=item['accent'])
            if cursor:
                values['cursor'] = cursor
            else:
                notices.append('No matching cursor installed; kept your pointer.')
        if 'tint' in parts:
            values['plus_style'] = plus_css(item['color'], item['tint'])
        elif legacy:
            values['plus_style'] = plus_css(item['color'])
        if 'shell' in parts:
            values['shell'] = palette_shell(studio, item, not legacy or 'tint' in parts)
    if not values:
        raise StudioError(' '.join(notices))
    result = studio.apply(complete=group == 'os', **values)
    return ' '.join([result, *notices])


# The Win11 catalog sample is byte-identical to the generic folder in the
# bundled Windows-11-Icons pack. Previewing a card never extracts the archive.
WIN11_SAMPLE = MEDIA / 'families/win11_0.svg'
WIN11_FOLDERS = (
    'folder', 'user-desktop', 'user-home', 'folder-open', 'folder-documents',
    'folder-download', 'folder-music', 'folder-pictures', 'folder-video',
    'folder-publicshare', 'folder-templates', 'folder-network', 'folder-bookmark',
    'folder-cloud', 'folder-dropbox', 'folder-github', 'folder-image-people',
    'folder-root', 'folder-saved-search', 'folder-temp', 'network-server',
)
WIN11_FILES = {name: f'places/48/{name}.svg' for name in WIN11_FOLDERS}
WIN11_FILES.update({'computer': 'devices/scalable/computer.svg', 'file-manager': 'apps/scalable/file-manager.svg'})


# The bundled Win11 SVGs use different hues for each special folder. Map
# equivalent paints to the same tonal ramp; never change paths, alpha, embedded
# artwork, gradient coordinates, neutral highlights or symbolic icons.
# Positive amounts blend toward white, negative toward black.
WIN11_SHADES = {
    .48: '3fe3e7 fce798 37d4e1 b3c4d5 38c494 f09154 27aee9 b87bf7 4ad2e3',
    .30: 'fddb7a ffd970 ffd96e ffd561',
    0: '066bbc 72d406 ffc937 086ebd 6986a3 0099a6 9d66af 0669bc 8e4beb 8660c5',
    -.10: 'fcbc19 0172cd 637e8d 047e5c bf6313 0272cb 825dbf 09759f',
    -.20: 'f4b61f 056abe 516775 06755d 985433 0768ba 7554b0 1f5e90 e2b24b',
    -.28: 'de9e00 e4a729 0b5aa5 445865 217576 7f4947 0a5ba8 6d4ea5 29548a eaad25',
    -.40: 'b78815 104a8d 303f4c 0c575f 4f366f 104a8c 5e4390 463675',
    -.52: '0f4f68 523b80 5e438f 4d3678 a67100 c68d00 be900d bf910d a57001 a87704',
    -.68: '03355e 352559 3c2a62 412e69',
}
WIN11_PAINT = re.compile(r'((?:stop-color|fill|stroke)(?:="|:)#)([0-9a-fA-F]{6})(?=[";])')


def folder_svg(item, source=WIN11_SAMPLE):
    """Render the palette's Win11 vector for both preview and installation."""
    color = item['color']
    if not re.fullmatch('#[0-9a-fA-F]{6}', color):
        raise ValueError('Invalid Plus! folder color.')
    rgb = [int(color[n:n+2], 16) for n in (1, 3, 5)]
    paints = {}

    for amount, originals in WIN11_SHADES.items():
        end = 255 if amount > 0 else 0
        shade = ''.join(f'{round(c + (end - c) * abs(amount)):02x}' for c in rgb)
        paints.update(dict.fromkeys(originals.split(), shade))

    svg = source.read_text()
    if source.name == 'file-manager.svg':
        # The launcher expresses the two gold folder stops as CSS percentages.
        # Keep its distinctive blue handle and white highlights.
        svg = svg.replace('rgb(100%,84.313725%,38.039216%)', '#fce798')
        svg = svg.replace('rgb(96.470588%,70.980392%,1.568627%)', '#ffc937')
    return WIN11_PAINT.sub(lambda m: m[1] + paints.get(m[2].lower(), m[2]), svg)


WIN11_NAMES = ('RTD-Windows-11-Icons', 'Windows-11-Icons')


def installed_win11(inventory):
    """Check the existing icon inventory without extracting files while browsing."""

    for name in WIN11_NAMES:
        if name not in inventory:
            continue
        try:
            base = Path(inventory[name]).resolve()

            for relative in WIN11_FILES.values():
                svg = base / relative
                if not svg.is_file() or not svg.resolve().is_relative_to(base):
                    break
            else:
                if (base / WIN11_FILES['folder']).read_bytes() == WIN11_SAMPLE.read_bytes():
                    return name, base

        except (OSError, RuntimeError):
            continue

    return None


def win11_base(studio):
    """Reuse the shared installer registration, including its collision prefix."""
    from theme_archives import Library
    from studio import StudioError
    inventory = studio.installed()['icons']
    installed = installed_win11(inventory)
    if installed:
        return installed
    # A standalone checkout may have neither registration. Keep unrelated
    # sets intact and reuse the archive library's verification and repair.

    for candidate in reversed(WIN11_NAMES):
        if candidate not in inventory:
            Library(studio).prepare({'icons': candidate})
            installed = installed_win11(studio.installed()['icons'])
            if installed:
                return installed

    raise StudioError('The Win11 icon pack is incomplete or modified. Repair RTD Themes and try again.')


def install_icons(places, item, source):
    """Fill gaps only; reuse the bundled pack's file-manager and folder aliases."""

    for name, relative in WIN11_FILES.items():
        dest = places / (name + '.svg')
        if not dest.is_symlink() and not dest.exists():
            svg = folder_svg(item, source / relative)
            with dest.open('x') as stream:
                stream.write(svg)

    aliases = dict.fromkeys(('org.gnome.Nautilus', 'nautilus', 'system-file-manager'), 'file-manager')
    folders = source / 'places/48'

    for alias in folders.glob('*.svg'):
        if alias.is_symlink():
            original = alias.resolve()
            if original.parent == folders and original.stem in WIN11_FOLDERS:
                aliases[alias.stem] = original.stem

    for alias, original in aliases.items():
        dest = places / (alias + '.svg')
        if not dest.is_symlink() and not dest.exists():
            dest.symlink_to(original + '.svg')


def palette_icons(studio, item, *, pack=None):
    """Choose icons that complement the palette."""
    # A new name switches GTK's icon cache and keeps the previous Plus! set
    # (including personal edits) available for Undo and saved looks.
    base, source = pack or win11_base(studio)
    name = ('RTD-Plus-Win11-alt-' if base.startswith('RTD-') else 'RTD-Plus-Win11-') + item['id']
    target = studio.safe(studio.data / 'icons' / name)
    index = (f'[Icon Theme]\nName={name}\nInherits={base},Adwaita,hicolor\n'
             'Directories=places\n\n[places]\nType=Scalable\nSize=64\nMinSize=16\nMaxSize=512\nContext=Places\n')
    if target.exists() or target.is_symlink():
        descriptor = target / 'index.theme'
        places = target / 'places'
        if (target.is_symlink() or descriptor.is_symlink() or not descriptor.is_file()
                or descriptor.read_text() != index or places.is_symlink() or not places.is_dir()):
            raise ValueError(f'Cannot update unrecognized icon folder: {target}. Move it aside and retry.')
        install_icons(places, item, source)
        return name
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / name
        places = stage / 'places'
        places.mkdir(parents=True)
        (stage / 'index.theme').write_text(index)
        install_icons(places, item, source)

        for notice in ('AUTHORS', 'COPYING'):
            path = source / notice
            if path.is_file() and not path.is_symlink():
                shutil.copyfile(path, stage / notice)

        stage.rename(target)
    return name


# Only full-color folder artwork is overridden. Leave symbolic sidebar icons,
# application logos, file types and devices to the Look's selected family.
LOOK_MARKS = {
    'user-desktop': 'M-10 12h20v12h-20z M-5 27H5 M0 24v3',
    'user-home': 'M-9 19l9-8 9 8 M-6 17v9h12v-9',
    'folder-documents': 'M-6 11h8l5 5v11H-6z M-3 19h7m-7 4h7',
    'folder-download': 'M0 11v11m-5-5 5 5 5-5 M-8 26H8',
    'folder-music': 'M-4 23V13l11-2v10 M-4 23a3 2 0 1 1-6 0a3 2 0 1 1 6 0 M7 21a3 2 0 1 1-6 0a3 2 0 1 1 6 0',
    'folder-pictures': 'M-9 12H9v14H-9z M-8 24l6-6 4 4 3-3 4 4 M4 16h1',
    'folder-video': 'M-9 12H9v14H-9z M-2 16l5 3-5 3z',
    'folder-publicshare': 'M-8 26v-4h16v4 M0 12a4 4 0 1 1 0 8a4 4 0 1 1 0-8',
    'folder-templates': 'M-7 11H3l4 4v12H-7z M3 11v5h4',
}


def look_folder(color, symbol):
    """Render the same original vector in a Look preview and its scalable icon theme."""
    if not re.fullmatch('#[0-9a-fA-F]{6}', color):
        raise ValueError('Invalid Look color.')
    mark = LOOK_MARKS.get(symbol, '')
    return f'''<path fill="{color}" d="M-21 2q0-5 5-5h11l6 6h15q5 0 5 5v21h-42Z"/>
<rect x="-21" y="6" width="42" height="26" rx="4" fill="white" opacity=".23"/>
<path stroke="white" opacity=".6" stroke-width="2" d="M-18 7h36"/>
<path d="{mark}" fill="none" stroke="#101624" stroke-opacity=".72" stroke-width="2.1"
 stroke-linecap="round" stroke-linejoin="round"/>'''


def look_icons(studio, look, base):
    """Keep overlays immutable so changing a palette cannot invalidate older Undo entries."""
    import hashlib
    if not re.fullmatch(r'[\w .+-]+', base):
        raise ValueError('Invalid icon family name.')
    artwork = {symbol: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-24 -10 48 48" width="64" height="64">'
               + look_folder(look['color'], symbol) + '</svg>' for symbol in ('folder', 'folder-open', *LOOK_MARKS)}
    version = hashlib.sha256((base + ''.join(artwork.values())).encode()).hexdigest()[:10]
    name = f"RTD-Look-{look['id']}-{version}"
    target = studio.safe(studio.data / 'icons' / name)
    index = (f'[Icon Theme]\nName={name}\nInherits={base},Adwaita,hicolor\nX-RTD-Base={base}\n'
             'Directories=places\n\n[places]\nType=Scalable\nSize=64\nMinSize=16\nMaxSize=512\nContext=Places\n')
    files = {'index.theme': index, **{f'places/{key}.svg': value for key, value in artwork.items()}}
    if target.is_symlink() or (target / 'places').is_symlink():
        raise ValueError(f'Cannot use redirected icon theme: {target}')
    if target.exists():

        for relative, expected in files.items():
            path = target / relative
            if path.is_symlink() or not path.is_file() or path.read_text() != expected:
                raise ValueError(f'Changed Look icons at {target}. Move the folder aside and retry.')

        return name
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / name
        (stage / 'places').mkdir(parents=True)

        for relative, text in files.items():
            (stage / relative).write_text(text)

        stage.rename(target)
    return name


def inherited_icons(studio, name):
    """Identify the protected base family for removal checks and saved looks."""
    if not name or not re.fullmatch(r'RTD-Look-[a-z0-9-]+', name):
        return None
    index = studio.safe(studio.data / 'icons' / name / 'index.theme')
    if index.is_file():
        match = re.search(r'^X-RTD-Base=(.+)$', index.read_text(), re.M)
        if match:
            return match[1]
    return None
