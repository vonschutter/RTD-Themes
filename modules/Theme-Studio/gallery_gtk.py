#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  gallery_gtk.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Native Theme Studio galleries for installed styles, looks and rotating wallpapers.
#:: Value:        Browse alternatives without applying each one.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Native Theme Studio galleries for installed styles, looks and rotating wallpapers.

Run rtd-theme-studio as the desktop user. Choose Wallpapers → Browse for a single
image, or select a collection and rotate it. Widget Themes, GNOME Shell Themes and
Icons each apply one component. Select panel switches before applying a Shell card. Shell thumbnails sample panel and menu CSS; the separate family catalog manages downloads. Requires GTK4,
Libadwaita and PyGObject. Studio's worker handles repairs, consent and Undo.
No background process, elevation or unattended work is started by these controls.
"""
from pathlib import Path
import re
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor

import gi
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk

import presets
import wallpapers
from studio import INTERFACE, SHELL, StudioError
from gtk4_styles import look_surfaces

VERTICAL = Gtk.Orientation.VERTICAL


def window_art(dark, color, *, desktop=False, classic=False, palette=None):
    """Illustrate a Files window, rather than loading foreign CSS into Studio."""
    bg, ink, side, head = look_surfaces(dark)
    palette = palette or {}
    bg = palette.get('view_bg_color', palette.get('theme_base_color', bg))
    ink = palette.get('theme_fg_color', ink)
    side = palette.get('sidebar_bg_color', palette.get('theme_bg_color', side))
    head = palette.get('headerbar_bg_color', palette.get('theme_bg_color', head))
    head_ink = palette.get('headerbar_fg_color', ink)
    radius = 2 if classic else 16
    if classic:
        head = color
        bg, side, ink = ('#232529', '#373b40', '#ffffff') if dark else ('#ffffff', '#c0c0c0', '#111111')
    folders = ''
    samples = [('Desktop', 'user-desktop'), ('Documents', 'folder-documents'), ('Downloads', 'folder-download'),
               ('Music', 'folder-music'), ('Pictures', 'folder-pictures'), ('Videos', 'folder-video')]

    for i, (label, symbol) in enumerate(samples):
        x, y = 172 + i % 3 * 84, 76 + i // 3 * 74
        folders += f'''<g transform="translate({x} {y})">
          {presets.look_folder(color, symbol)}
          <text y="47" text-anchor="middle" fill="{ink}">{label}</text></g>'''

    sidebar = ''.join(f'<text x="32" y="{80+i*27}" fill="{ink}">{label}</text>'
                      for i, label in enumerate(('Home', 'Recent', 'Starred', 'Music', 'Pictures')))
    tray = ''
    if desktop:
        tray = '''<rect width="560" height="19" fill="#12131a" opacity=".91"/>
          <text x="16" y="13" fill="white">Activities</text><text x="251" y="13" fill="white">Fri  10:28</text>
          <path stroke="white" stroke-width="3" d="M502 9h6m6 0h8m6 0h12"/>
          <rect x="162" y="266" width="236" height="42" rx="17" fill="#12131a" opacity=".76"/>'''
        marks = ('<circle cx="13" cy="13" r="8"/><path d="M17 9l-3 5-5 3 3-5Z"/>',
                 '<path d="M5 8h6l2 2h8v9H5Z" fill="white"/>',
                 '<path d="M4 19l7-7 4 4 3-3 4 6Z" fill="white"/><circle cx="16" cy="8" r="2"/>',
                 '<path d="M10 16V7l9-2v9M5 18a3 2 0 1 0 6 0a3 2 0 1 0-6 0M13 16a3 2 0 1 0 6 0a3 2 0 1 0-6 0"/>',
                 '<path d="M5 6l7 7-7 6m8 0h8"/>',
                 '<circle cx="13" cy="13" r="8"/><path d="M13 7v7l5 2"/>',
                 ''.join(f'<circle cx="{x}" cy="{y}" r="1" fill="white"/>' for x in (6,13,20) for y in (6,13,20)))

        for i, c in enumerate(('#ed704a', color, '#4fa6ed', '#8655b9', '#31333e', '#e7a029', '#596270')):
            tray += f'''<g transform="translate({172+i*31} 274)">
                <rect width="26" height="26" rx="7" fill="{c}"/>
                <g fill="none" stroke="white" stroke-width="2" stroke-linejoin="round">{marks[i]}</g></g>'''

    else:
        tray = f'<rect width="560" height="315" rx="16" fill="{color}" opacity=".23"/>'
    placement = 'translate(96 38) scale(.93)' if desktop else 'translate(60 30) scale(1.1)'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="560" height="315" viewBox="0 0 560 315"
      font-family="Cantarell, sans-serif" font-size="12">{tray}
      <g transform="{placement}">
      <rect x="-5" y="7" width="410" height="240" rx="{radius+4}" fill="#000" opacity=".14"/>
      <rect y="4" width="400" height="233" rx="{radius}" fill="#000" opacity=".2"/>
      <rect width="400" height="230" rx="{radius}" fill="{bg}"/>
      <path d="M0 36h120v194H{radius}Q0 230 0 {230-radius}Z" fill="{side}"/>
      <rect width="400" height="49" rx="{radius}" fill="{head}"/>
      <rect y="30" width="400" height="19" fill="{head}"/>
      <path d="M0 49h400M120 49v181" stroke="{ink}" opacity=".12"/>
      <g fill="{'white' if classic else head_ink}"><text x="18" y="32" font-size="24">‹   ›</text>
      <text x="185" y="30" font-size="15" font-weight="bold">Home</text>
      <text x="272" y="30" font-size="16">≡</text>
      <path d="M304 27h10m20-8h9v9h-9z" fill="none" stroke="{'white' if classic else head_ink}" stroke-width="1.6"/>
      <circle cx="309" cy="24" r="12" opacity=".12"/>
      <circle cx="339" cy="24" r="12" opacity=".12"/>
      <circle cx="374" cy="24" r="12" opacity=".12"/>
      <text x="368" y="30" font-size="16">×</text></g>
      <rect x="8" y="63" width="104" height="25" rx="6" fill="{color}" opacity=".28"/>
      <circle cx="21" cy="75" r="5" fill="{color}"/>{sidebar}{folders}</g></svg>'''


def dark_variant(name):
    """Choose the dark counterpart of a theme."""
    lower = name.casefold()
    return 'darker' not in lower and any(word in lower for word in
                                         ('dark', 'black', 'nord', 'dracula', 'mocha', 'midnight'))


def sample_accent(lower):
    """Sample a representative accent for the preview."""
    colors = {'red': '#e05252', 'green': '#40996c', 'pink': '#d95992', 'purple': '#9060c8',
              'orange': '#eb792f', 'teal': '#249c99', 'yellow': '#d3a325', 'grey': '#77838e',
              'orchis': '#7264de', 'dracula': '#ab80f0', 'classic': '#000080', '95': '#000080',
              'arc': '#5294e2', 'fluent': '#0078d4', 'whitesur': '#1676ea', 'matcha': '#2eb398',
              'yaru': '#e95420', 'catppuccin': '#a477ed', 'gruvbox': '#bb8435',
              'everforest': '#76966a', 'mint': '#70aa69', 'graphite': '#687584', 'nord': '#76a5b8'}
    return next((value for word, value in colors.items() if word in lower), '#3584e4')


@lru_cache(maxsize=128)
def theme_sample(name, directory=''):
    """Use installed GTK palette declarations when available; fall back to variant names."""
    lower = name.casefold()
    dark = dark_variant(name)
    color = sample_accent(lower)
    palette = {}
    if 'darker' in lower:
        palette.update(headerbar_bg_color='#383c4a', headerbar_fg_color='#ffffff')

    for version in ('gtk-3.0', 'gtk-4.0'):
        path = Path(directory or '.') / version / 'gtk.css'
        if not directory or not path.is_file():
            continue
        try:
            with path.open(errors='replace') as stream:
                text = stream.read(256 * 1024)
        except OSError:
            continue
        # Arc and Yaru put their declarations in a local GResource. Read
        # only the named CSS data, never register it in Studio's display.
        bundle = path.with_name('gtk.gresource')
        imported = re.search(r'resource://(/[\w./-]+\.css)', text)
        if imported and bundle.is_file():
            try:
                resource = Gio.Resource.load(str(bundle))
                css = resource.lookup_data(imported[1], Gio.ResourceLookupFlags.NONE)
                text += css.get_data()[:1024 * 1024].decode(errors='replace')
            except GLib.Error:
                pass
        palette.update(re.findall(r'@define-color\s+([\w-]+)\s+(#[0-9a-fA-F]{6})\s*;', text))

    color = palette.get('accent_bg_color', palette.get('theme_selected_bg_color', color))
    return window_art(dark, color, classic='95' in lower or 'classic' in lower, palette=palette)


@lru_cache(maxsize=128)
def shell_sample(name, directory=''):
    """Illustrate the top bar and open Quick Settings, not an application window."""
    from gnome_extensions import shell_colors
    colors = shell_colors(name, directory, sample_accent(name.casefold()))
    bar, ink = colors['bar_ink'], colors['ink']
    gap, radius = colors['inset'], colors['corners']
    buttons = ''

    for i, (label, glyph) in enumerate((
            ('Wi-Fi', 'M0 5Q10 -3 20 5 M4 10Q10 5 16 10 M8 15Q10 13 12 15'),
            ('Bluetooth', 'M4 3L15 13L9 18V0L15 5L4 15'),
            ('Night Light', 'M12 0A9 9 0 1 0 20 12A9 9 0 0 1 12 0Z'),
            ('Dark Style', 'M10 1A8 8 0 1 0 10 17A8 8 0 1 0 10 1V17'))):
        on = i < 2
        bg, fg = (colors['accent'], colors['active']) if on else (ink, ink)
        buttons += f'''<g transform="translate({220 + i % 2 * 157} {181 + i // 2 * 51})">
            <rect width="148" height="42" rx="{radius}" fill="{bg}" opacity="{1 if on else .11}"/>
            <path transform="translate(13 12)" d="{glyph}" fill="none" stroke="{fg}" stroke-width="2"/>
            <text x="44" y="26" fill="{fg}">{label}</text></g>'''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="560" height="315" viewBox="0 0 560 315"
        font-family="Cantarell,sans-serif" font-weight="bold" font-size="15">
      <defs><linearGradient id="sky" x2="1" y2="1">
        <stop stop-color="#8199b9"/><stop offset="1" stop-color="#354063"/>
      </linearGradient></defs>
      <rect width="560" height="315" rx="12" fill="url(#sky)"/>
      <path d="M0 168L65 107L168 209L238 145L444 315H0Z" fill="#546b93"/>
      <path d="M0 264L151 161L340 315H0Z" fill="#374b72"/>
      <rect x="{gap}" y="{gap}" width="{560-2*gap}" height="36" rx="{colors['radius']}" fill="{colors['bar']}"/>
      <g transform="translate(0 {gap})" fill="{bar}">
        <rect x="24" y="15" width="25" height="6" rx="3"/><circle cx="59" cy="18" r="3" opacity=".6"/>
        <text x="280" y="24" text-anchor="middle">Fri  10:28</text>
        <path d="M465 15q10-8 20 0l-10 11zM492 16h4l6-5v15l-6-5h-4zM512 13h20v11h-20z"/>
      </g>
      <rect x="202" y="58" width="342" height="238" rx="{radius}" fill="#101825" opacity=".25"/>
      <rect x="202" y="53" width="342" height="237" rx="{radius}" fill="{colors['paper']}"/>
      <g fill="{ink}"><text x="225" y="87">84%</text>
        <g fill="none" stroke="{ink}" stroke-width="2.4">
          <circle cx="455" cy="81" r="8"/><circle cx="455" cy="81" r="2"/>
          <path d="M481 80v-5a5 5 0 0 1 10 0v5m-12 0h14v10h-14zM517 70v10m-5-6a9 9 0 1 0 10 0"/>
        </g>
        <path d="M225 117h6l8-6v20l-8-6h-6z"/><circle cx="234" cy="155" r="7"/>
        <path d="M260 121h250M260 155h250" stroke="{ink}" opacity=".18" stroke-linecap="round" stroke-width="8"/>
        <path d="M260 121h167M260 155h111" stroke="{colors['accent']}" stroke-linecap="round" stroke-width="8"/>
        <circle cx="427" cy="121" r="7"/><circle cx="371" cy="155" r="7"/>
      </g>{buttons}</svg>'''


def icon_sample(directory):
    """Read four representative files, not a complete icon index for each variant."""
    base = Path(directory)
    locations = [base / 'places'] + [base / pattern.format(size) for size in ('scalable', '64', '64x64', '48', '48x48', '96', '32')
                 for pattern in ('places/{}', '{}/places')]
    locations = [p for p in locations if p.is_dir()]
    row = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER, margin_top=16, margin_bottom=16)

    for symbol in ('folder', 'user-home', 'folder-pictures', 'user-trash'):
        path = next((p for folder in locations for ext in ('.svg', '.png')
                     if (p := folder / (symbol + ext)).is_file()), None)
        image = Gtk.Image.new_from_file(str(path)) if path else Gtk.Image.new_from_icon_name(symbol)
        image.set_pixel_size(52)
        row.append(image)

    return row


def icon_family(path):
    """Resolve related icon variants to a family."""
    if Path(path).name == 'Adwaita':
        return True
    try:
        index = (Path(path) / 'index.theme').read_text(errors='replace')
    except OSError:
        return False
    return bool(re.search(r'^Directories\s*=\s*\S', index, re.M)) and not re.search(
        r'^Hidden\s*=\s*true', index, re.M | re.I)


def clear(container):
    """Remove widgets from the gallery container."""

    while child := container.get_first_child():
        container.remove(child)


class Installed:
    """One installed-first browser for GTK/Shell variants and icon packs."""

    def __init__(self, window, studio, kind, title, thumbnail):
        """Initialize the gallery navigation and selection."""
        self.window, self.studio, self.kind = window, studio, kind
        self.thumbnail = thumbnail
        self.component = 'gtk' if kind == 'theme' else kind
        self.sample = shell_sample if kind == 'shell' else theme_sample
        self.inventory = None
        self.page = page = window.page(kind, title)
        top = Gtk.Box(spacing=10)
        page.append(top)
        self.heading = Gtk.Label(xalign=0, hexpand=True, wrap=True, css_classes=['title-3'])
        top.append(self.heading)
        self.toggle = Gtk.ToggleButton(label='Add or Remove ' + title)
        top.append(self.toggle)
        self.toggle.connect('toggled', self.switch)
        if kind == 'shell':
            self.panel_options = Gtk.Box(spacing=16)
            self.floating = Gtk.CheckButton(label='Floating top panel')
            self.transparent = Gtk.CheckButton(label='Transparent top panel')
            self.panel_options.append(self.floating)
            self.panel_options.append(self.transparent)
            self.panel_options.append(Gtk.Label(label='Apply with a theme below', wrap=True,
                                               css_classes=['dim-label']))
            page.append(self.panel_options)
        self.installed, self.catalog = window.flow(), window.flow()
        page.append(self.installed)
        self.catalog.set_visible(False)
        page.append(self.catalog)
        self.remove = {}
        self.title = title

    def switch(self, *_):
        """Change the active gallery category."""
        catalog = self.toggle.get_active()
        self.toggle.set_label('Back to Installed' if catalog else 'Add or Remove ' + self.title)
        self.installed.set_visible(not catalog)
        self.catalog.set_visible(catalog)
        if self.kind == 'shell':
            self.panel_options.set_visible(not catalog)
        self.window.search.set_text('')
        self.page.get_parent().get_vadjustment().set_value(0)
        self.render()

    def render(self):
        """Populate the current gallery view."""
        if self.inventory is None:
            return
        if self.toggle.get_active():
            self.heading.set_label('Install or remove shared widget and Shell families. Apply each style separately.'
                                   if self.kind != 'icons' else 'Manage families · only Studio installations can be removed')
            return
        themes = self.kind != 'icons'
        entries = self.inventory[self.component]
        names = sorted(entries if themes else self.icon_names, key=str.casefold)
        if self.kind == 'shell':
            names = [name for name in names if not re.fullmatch(r'RTD-Panel-[01]{2}-[0-9a-f]{16}', name)]
            names.insert(0, '')
        query = self.window.search.get_text().strip().casefold()
        labels = {name: name or 'GNOME default' for name in names}
        if self.kind == 'shell':

            for name in names:
                generated = re.fullmatch(r'RTD-OS-(classic|win10)-(light|dark)-[a-f0-9]{10}', name)
                if generated:
                    family = 'Windows 95 Classic' if generated[1] == 'classic' else 'Windows 10'
                    labels[name] = f'{family} · {generated[2].title()}'

        names = [name for name in names if query in labels[name].casefold() or query in name.casefold()]
        title = {'theme': 'Installed widget themes', 'shell': 'Available Shell themes', 'icons': 'Installed icons'}
        self.heading.set_label(f'{title[self.kind]} · {len(names)}' if names else 'No matching variants')
        clear(self.installed)

        for name in names:
            card = Gtk.Box(orientation=VERTICAL, spacing=10, margin_top=6, margin_bottom=6,
                           margin_start=6, margin_end=6, css_classes=['card', 'studio-card'])
            spec = {self.component: name}
            if themes:
                from studio_gtk import svg_pixbuf
                svg = self.sample(name, entries.get(name, ''))
                detail = 'Panel and menus' if self.kind == 'shell' else 'GTK widgets'
                if self.kind == 'theme' and entries[name]:
                    directory = Path(entries[name])
                    versions = [v for v in ('3', '4') if (directory / f'gtk-{v}.0/gtk.css').is_file()]
                    detail = 'GTK ' + ' + '.join(versions)
                card.append(self.thumbnail(paintable=Gdk.Texture.new_for_pixbuf(svg_pixbuf(svg, 560, 315)),
                                           tooltip_text='Illustration of the variant and its palette'))
            else:
                card.append(icon_sample(entries[name]))
                detail = 'Desktop icons'
            display_name = labels[name]
            if not themes:
                base = presets.inherited_icons(self.studio, name)
                if base:
                    display_name = name.removeprefix('RTD-Look-').rsplit('-', 1)[0].replace('-', ' ').title()
                    detail = f'Look folders · {base}'
            card.append(Gtk.Label(label=display_name, xalign=0, ellipsize=3, max_width_chars=26,
                                  tooltip_text=name, css_classes=['title-3']))
            active = self.current.get(self.component, '') == name
            card.append(Gtk.Label(label=detail, xalign=0, css_classes=['dim-label']))
            reapply = themes and bool(name)
            label = ('Reapply' if reapply else 'In Use') if active else 'Apply'
            if self.kind == 'shell':
                button = Gtk.Button(label='Reapply' if active else 'Apply')
                if not active:
                    button.add_css_class('suggested-action')
                button.connect('clicked', self.apply_panel, name)
                card.append(button)
            else:
                self.window.button(card, label, lambda values=spec: self.studio.apply(**values),
                                   suggested=not active).set_sensitive(reapply or not active)
            self.installed.append(card)

    def apply_panel(self, button, name):
        """Read GTK state on the main thread, then prepare the variant off-thread."""
        flags = self.floating.get_active(), self.transparent.get_active()
        self.window.perform(lambda: presets.apply_panel(self.studio, name, *flags))

    def update(self, inventory, registry):
        """Update the visible selection."""
        self.inventory = inventory
        if self.kind != 'icons':
            self.sample.cache_clear()
        if self.kind == 'icons':
            self.icon_names = {name for name, folder in inventory['icons'].items() if icon_family(folder)}
        self.current = {}

        for kind, schema, key in [('gtk', INTERFACE, 'gtk-theme'), ('icons', INTERFACE, 'icon-theme'),
                                  ('shell', SHELL, 'name')]:
            if self.studio.settings.has(schema, key):
                self.current[kind] = self.studio.settings.get(schema, key).strip("'")

        if self.kind == 'shell':
            base, floating, transparent = presets.panel_selection(self.current.get('shell', ''), inventory['shell'])
            self.current['shell'] = base
            self.floating.set_active(floating)
            self.transparent.set_active(transparent)

        for family, button in self.remove.items():
            button.set_visible(family in registry)

        if self.window.stack.get_visible_child_name() == self.kind:
            self.render()


class Wallpapers:
    """Paged thumbnails keep the gallery bounded even for very large directories."""
    PAGE_SIZE = 12

    def __init__(self, window, studio, thumbnail):
        """Initialize the wallpaper browser and preview state."""
        self.window, self.studio, self.thumbnail = window, studio, thumbnail
        self.groups, self.custom, self.category = {}, {}, None
        self.page = 0
        self.loaded = False
        self.generation = 0
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix='wallpaper')
        box = window.page('wallpapers', 'Wallpapers')
        self.box = box
        header = Gtk.Box(spacing=10)
        box.append(header)
        self.back = Gtk.Button(icon_name='go-previous-symbolic', tooltip_text='All collections')
        self.back.connect('clicked', lambda *_: self.browse(None))
        header.append(self.back)
        self.title = Gtk.Label(halign=Gtk.Align.START, hexpand=True, css_classes=['title-3'])
        header.append(self.title)
        self.selection = Gtk.Button(label='My Selection (0)')
        self.selection.connect('clicked', lambda *_: self.browse('My Selection'))
        header.append(self.selection)
        more = Gtk.MenuButton(label='Get More Wallpapers')
        pop = Gtk.Popover()
        menu = Gtk.Box(orientation=VERTICAL, spacing=6)

        for label, action in [('Choose Pictures…', Gtk.FileChooserAction.OPEN),
                              ('Add a Folder…', Gtk.FileChooserAction.SELECT_FOLDER)]:
            button = Gtk.Button(label=label)
            button.connect('clicked', lambda _, a=action: (pop.popdown(), self.choose(a)))
            menu.append(button)

        menu.append(Gtk.LinkButton(uri='https://unsplash.com/wallpapers', label='Find Wallpapers Online ↗'))
        pop.set_child(menu)
        more.set_popover(pop)
        header.append(more)
        controls = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, min_children_per_line=1,
                               max_children_per_line=6, column_spacing=8, row_spacing=6)
        box.append(controls)
        interval = Gtk.Box(spacing=6)
        interval.append(Gtk.Label(label='Change every'))
        self.timer = Gtk.SpinButton.new_with_range(1, 1440, 1)
        self.timer.set_value(15)
        interval.append(self.timer)
        interval.append(Gtk.Label(label='min'))
        controls.append(interval)
        self.fade = Gtk.DropDown.new_from_strings(['Instant', 'Fade · 1 s', 'Fade · 5 s', 'Fade · 10 s', 'Fade · 30 s'])
        self.fade.set_selected(2)
        controls.append(self.fade)
        self.shuffle = Gtk.CheckButton(label='Shuffle')
        controls.append(self.shuffle)
        self.mode = Gtk.DropDown.new_from_strings(['Both modes', 'Light only', 'Dark only'])
        controls.append(self.mode)
        self.play = Gtk.Button(label='Start Slideshow', css_classes=['suggested-action'])
        self.play.connect('clicked', lambda *_: self.apply(self.items(), self.category == 'Mojave · Day and Night'))
        controls.append(self.play)
        self.hint = Gtk.Label(xalign=0, wrap=True, css_classes=['dim-label'])
        box.append(self.hint)
        pager = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        self.previous = Gtk.Button(icon_name='go-previous-symbolic', tooltip_text='Previous page')
        self.next = Gtk.Button(icon_name='go-next-symbolic', tooltip_text='Next page')
        self.counter = Gtk.Label()
        self.previous.connect('clicked', lambda *_: self.turn(-1))
        self.next.connect('clicked', lambda *_: self.turn(1))

        for widget in (self.previous, self.counter, self.next):
            pager.append(widget)

        self.pager = pager
        box.append(pager)
        self.grid = window.flow()
        box.append(self.grid)

    def enter(self):
        """Enter the selected wallpaper collection."""
        if self.loaded:
            self.render()
            return
        def load():
            """Load wallpaper candidates for the current view."""
            groups = wallpapers.collections()
            folder = wallpapers.rtd_directory()
            pair = [folder / f'Mojave{m}.jpg' for m in ('Day', 'Night')]
            if all(p.is_file() for p in pair):
                groups['Mojave · Day and Night'] = pair
            GLib.idle_add(self.ready, groups)
            return 'Wallpaper collections ready.'
        self.window.perform(load)

    def ready(self, groups):
        """Present completed wallpaper discovery results."""
        self.groups = groups
        self.loaded = True
        self.render()
        return False

    def choose(self, action):
        """Open a chooser for an external picture."""
        dialog = Gtk.FileChooserNative(title='Add to My Selection', transient_for=self.window, action=action,
                                       accept_label='Add', cancel_label='Cancel', select_multiple=True)
        if action == Gtk.FileChooserAction.OPEN:
            filt = Gtk.FileFilter()
            filt.set_name('Wallpaper images')

            for ext in wallpapers.FORMATS:
                filt.add_pattern('*' + ext)
                filt.add_pattern('*' + ext.upper())

            dialog.add_filter(filt)
        self.chooser = dialog

        def chosen(chooser, response):
            """Accept the selected file from the chooser."""
            if response == Gtk.ResponseType.ACCEPT:
                picked = [Path(f.get_path()) for f in chooser.get_files() if f.get_path()]
                def collect():
                    """Gather pictures for the current collection."""
                    photos = [p for item in picked for p in (wallpapers.pictures(item) if item.is_dir() else [item])
                              if p.suffix.lower() in wallpapers.FORMATS]
                    if not photos:
                        raise StudioError('No supported pictures found. Choose local image files or another folder.')
                    GLib.idle_add(self.add, photos)
                    return 'Added pictures to My Selection. Keep the originals in place.'
                self.window.perform(collect)
            chooser.destroy()
            self.chooser = None
        dialog.connect('response', chosen)
        dialog.show()

    def add(self, paths):
        """Add a picture to the selection."""
        self.custom.update(dict.fromkeys(paths))
        self.browse('My Selection')
        return False

    def browse(self, name):
        """Browse available wallpaper sources."""
        self.category = name
        self.window.search.set_text('')
        self.turn(0, reset=True)

    def turn(self, offset, reset=False):
        """Move to another page of pictures."""
        self.page = 0 if reset else self.page + offset
        self.render()
        self.box.get_parent().get_vadjustment().set_value(0)

    def items(self):
        """Return the items for the visible page."""
        return list(self.custom) if self.category == 'My Selection' else self.groups.get(self.category, [])

    def apply(self, paths, daily=False):
        """Apply the selected desktop background."""
        options = dict(minutes=self.timer.get_value_as_int(), fade=[0, 1, 5, 10, 30][self.fade.get_selected()],
                       appearance=['both', 'light', 'dark'][self.mode.get_selected()],
                       shuffle=self.shuffle.get_active() and not daily, daily=daily)
        self.window.perform(lambda: wallpapers.apply(self.studio, paths, **options))

    def toggle(self, check, path):
        """Update membership in the wallpaper selection."""
        if check.get_active():
            self.custom[path] = None
        else:
            self.custom.pop(path, None)
        self.selection.set_label(f'My Selection ({len(self.custom)})')
        if self.category == 'My Selection':
            self.render()

    def preview(self, card, path):
        """Display a preview of the chosen picture."""
        picture = self.thumbnail(can_shrink=True)
        if hasattr(picture, 'set_content_fit'):
            picture.set_content_fit(Gtk.ContentFit.COVER)
        card.append(picture)
        generation = self.generation
        def show(pixbuf):
            """Open the requested gallery view."""
            if self.generation == generation:
                if pixbuf:
                    picture.set_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))
                else:
                    picture.set_tooltip_text('Cannot preview this file')
            return False
        def load():
            """Resolve the available entries."""
            if self.generation != generation:
                return
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 480, 270, True)
            except GLib.Error:
                pixbuf = None
            GLib.idle_add(show, pixbuf)
        self.pool.submit(load)

    def render(self):
        """Draw the current gallery entries."""
        if not self.loaded:
            return
        self.generation += 1
        clear(self.grid)
        self.selection.set_label(f'My Selection ({len(self.custom)})')
        query = self.window.search.get_text().casefold().strip()
        categories = self.category is None and not query
        self.title.set_label(self.category or ('Search results' if query else 'Collections'))
        self.back.set_visible(not categories)
        daily = self.category == 'Mojave · Day and Night'
        self.play.set_visible(self.category is not None)
        self.play.set_sensitive(bool(self.items()))
        self.play.set_label('Use Day and Night' if daily else ('Set Wallpaper' if len(self.items()) == 1 else 'Start Slideshow'))

        for widget in (self.timer, self.fade, self.shuffle):
            widget.set_sensitive(not daily)

        values = list(self.groups.items()) if categories else [
            (p, group) for group, paths in ([(self.category, self.items())] if self.category else self.groups.items())
            for p in paths if query in (group + ' ' + p.stem).casefold()]
        page_size = (len(values) or 1) if categories else self.PAGE_SIZE
        last = max(0, (len(values)-1) // page_size)
        self.page = min(last, max(0, self.page))
        self.pager.set_visible(last > 0)
        self.previous.set_sensitive(self.page > 0)
        self.next.set_sensitive(self.page < last)
        self.counter.set_label(f'{self.page+1} of {last+1}  ·  {len(values)} pictures')
        if not values:
            hint = 'Choose pictures from Get More Wallpapers or tick pictures in another collection.' if not query else 'No matching pictures.'
        elif categories:
            hint = 'Browse for one picture, or start a collection slideshow using the controls above.'
        elif daily:
            hint = 'Mojave changes at 06:00 and 18:00. Choose either picture below to keep it all day.'
        else:
            hint = 'Tick pictures to mix collections. Start Slideshow rotates the entire selected collection.'
        self.hint.set_label(hint)

        for key, value in values[self.page * page_size:(self.page + 1) * page_size]:
            card = Gtk.Box(orientation=VERTICAL, spacing=9, margin_top=6, margin_bottom=6,
                           margin_start=6, margin_end=6, css_classes=['card', 'studio-card'])
            cover = key
            if categories:
                preferred = {'Animals': 'Winter Owl', 'Nature': 'Yosemite Stillness',
                             'OS': 'Mojave Day', 'Things': 'Autumn Motorcycle',
                             'RTD Collection': 'MojaveNight', 'Studio Ghibli': 'Castle in the Meadow',
                             'SciFi': 'Andromeda', 'Travel': 'Amsterdam Canal'}
                cover = next((p for p in value if p.stem == preferred.get(key)), value[0])
            self.preview(card, cover)
            label = f'{key} · {len(value)}' if categories else key.stem.replace('_', ' ')
            card.append(Gtk.Label(label=label, xalign=0, css_classes=['heading'], ellipsize=3,
                                  max_width_chars=28, tooltip_text=label))
            row = Gtk.Box(spacing=8)
            card.append(row)
            if categories:
                browse = Gtk.Button(label='Browse', hexpand=True)
                browse.connect('clicked', lambda _, name=key: self.browse(name))
                row.append(browse)
                schedule = key == 'Mojave · Day and Night'
                play = Gtk.Button(label='Day and Night' if schedule else 'Start Slideshow', hexpand=True)
                play.connect('clicked', lambda _, paths=value, day=schedule: self.apply(paths, day))
                row.append(play)
            else:
                check = Gtk.CheckButton(label='Select', active=key in self.custom)
                check.connect('toggled', self.toggle, key)
                row.append(check)
                apply = Gtk.Button(label='Set Wallpaper', hexpand=True)
                apply.connect('clicked', lambda _, path=key: self.apply([path]))
                row.append(apply)
            self.grid.append(card)
