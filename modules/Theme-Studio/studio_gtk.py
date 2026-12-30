"""Theme Studio Plus! desktop editor. Run rtd-theme-studio without sudo to preview and apply looks.

Requires GTK 4, Libadwaita, PyGObject and the bundled application artwork.
Use rtd-theme-studio --terminal for the same backend without this window, or
rtd-theme-studio --noninteractive list installed for automation. Confirm host
changes before elevation. Reset confirms before setting aside personal GTK
styles and offers to quit Files; Undo restores the previous appearance.
Plus! previews full desktops and tinted Win11 folders without installation. Check
only the appearance components you want to apply in one undoable change.
Search Icons for Win11 to prepare the shared family or its Plus! variants.
Use Sounds to preview local audio and set events or GNOME login playback.
Failed actions open a dialog; cancellation does not.
"""
from pathlib import Path
import subprocess
import threading
import time

import theme_requirements as requirements
import presets
import sound_themes

from studio import ACCENTS, INTERFACE, StudioError, catalog, looks, read_json
from gtk4_styles import tint_sample


def plus_preview(item, dark):
    """Desktop screenshots are previews only; never install them as wallpaper."""
    variant = 'dark' if dark else 'light'
    path = presets.MEDIA / 'plus-previews' / f"{item['id']}-{variant}.jpg"
    return path if path.is_file() else Path(item['wallpaper'])


def quit_files(executable):
    """Ask the current Files instance to quit, without starting it or killing it."""
    from gi.repository import Gio, GLib

    def running():
        return bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                             'NameHasOwner', GLib.Variant('(s)', ('org.gnome.Nautilus',)), None,
                             Gio.DBusCallFlags.NONE, 1500, None).unpack()[0]

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        if not running():
            return True
        # Some Nautilus releases exit 255 even on success. Check that the
        # process released its application name instead of trusting the CLI.
        subprocess.run([executable, '--quit'], check=False, timeout=10)
        for _ in range(20):
            if not running():
                return True
            time.sleep(.1)
    except (OSError, subprocess.SubprocessError, GLib.Error):
        pass
    return False


def svg_pixbuf(svg, width, height):
    """Decode in-memory preview artwork at its display resolution."""
    import gi
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import GdkPixbuf
    loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.set_size(width, height)
    loader.write(svg.encode())
    loader.close()
    return loader.get_pixbuf()


def thumbnail_texture(path, desktop=None):
    """Rasterize at card resolution before allocating a GTK texture.

    A Picture's layout size does not bound decoding: loading thirty 4K SVGs
    directly retains hundreds of MiB of pixels, plus renderer copies. A 2x
    card preview keeps HiDPI detail without decoding desktop-size images.
    """
    import gi
    gi.require_version('Gdk', '4.0')
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import Gdk, GdkPixbuf
    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 560, 315, True)
    if desktop:
        # Composite a small schematic at preview resolution only. The actual
        # wallpaper is never stamped with the window or the taskbar.
        layer = svg_pixbuf(desktop_preview(desktop), pixbuf.get_width(), pixbuf.get_height())
        layer.composite(pixbuf, 0, 0, pixbuf.get_width(), pixbuf.get_height(),
                        0, 0, 1, 1, GdkPixbuf.InterpType.BILINEAR, 255)
    return Gdk.Texture.new_for_pixbuf(pixbuf)


def desktop_preview(item):
    """Schematic OS preview using the chosen accent and control placement."""
    mac = item['layout'] == 'dock'
    classic = item['id'].startswith('classic-')
    dark = item['mode'] == 'dark'
    paper = '#28292c' if dark else '#fafafa'
    bar = ('#383c41' if dark else '#c0c0c0') if classic else paper
    ink = '#eeeeee' if dark else '#333333'
    strip = item['color'] if classic else bar
    buttons = ''.join(f'<circle cx="{162+i*17}" cy="78" r="6" fill="{c}"/>'
                      for i, c in enumerate(('#ff605c', '#ffbd44', '#00ca4e')))
    if not mac:
        buttons = f'<path d="M354 82h11m10-10h11v11h-11zM398 72l11 11m0-11-11 11" fill="none" stroke="{"white" if classic else ink}" stroke-width="2"/>'
    tray = ('<rect width="560" height="15" opacity=".8"/><rect x="163" y="257" width="234" height="48" rx="14" opacity=".83"/>'
            if mac else '<rect y="273" width="560" height="42"/>')
    icons = ''.join(f'<rect x="{(176 if mac else 18)+i*36}" y="{267 if mac else 282}" rx="{7 if mac else 2}" width="27" height="27" fill="{color}"/>'
                    for i, color in enumerate(('#328bec', '#f3b92b', '#e65f59', '#63bf83', '#459ccc', '#9666de')))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="560" height="315" viewBox="0 0 560 315">
<rect x="131" y="69" width="300" height="167" rx="8" fill="#000" opacity=".18"/>
<rect x="132" y="56" width="296" height="170" rx="{12 if mac else 0}" fill="{paper}" stroke="{bar}" stroke-width="5"/>
<rect x="134" y="58" width="292" height="39" rx="{10 if mac else 0}" fill="{strip}"/>{buttons}
<path d="M138 98h90v122h-90z" fill="{ink}" opacity=".09"/>
<rect x="144" y="112" width="78" height="19" rx="3" fill="{item['color']}"/>
<path d="M153 148h57m-57 18h43m-43 18h55m44-59h131m-131 18h92m-92 18h110" stroke="{ink}" opacity=".37" stroke-width="5"/>
<rect x="342" y="185" width="68" height="25" rx="{7 if mac else 0}" fill="{item['color']}"/>
<g fill="{bar}">{tray}</g>{icons}</svg>'''


def create_application(studio):
    try:
        import gi
        gi.require_version('Gtk', '4.0')
        gi.require_version('Adw', '1')
        from gi.repository import Adw, Gio, GLib, Gtk
        if not Gtk.init_check():
            raise StudioError('No graphical display is available. Use --terminal inside your GNOME session.')
    except (ImportError, ValueError) as error:
        raise StudioError('GTK4 and Libadwaita Python bindings are required. Use --terminal, or install your distribution’s GTK4/Libadwaita introspection packages.') from error

    class Thumbnail(Gtk.Picture):
        # SVG intrinsic dimensions must not force one 3840-pixel-wide FlowBox column.
        def do_measure(self, orientation, for_size):
            if orientation == Gtk.Orientation.HORIZONTAL:
                return (240, 280, -1, -1)
            height = round((for_size if for_size > 0 else 280) * 9 / 16)
            return (height, height, -1, -1)

    class Window(Adw.ApplicationWindow):
        def __init__(self, app):
            super().__init__(application=app, title='Theme Studio Plus!', default_width=1120, default_height=800)
            Gtk.IconTheme.get_for_display(self.get_display()).add_search_path(str(presets.MEDIA))
            self.set_icon_name('rtd-theme-studio')
            self.busy = False
            provider = Gtk.CssProvider()
            provider.load_from_data(b'.studio-card { padding: 14px; } .plus-preview { padding: 0; } .studio-tabs button { padding: 5px 10px; }')
            Gtk.StyleContext.add_provider_for_display(self.get_display(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            self.connect('close-request', lambda *_: self.busy)
            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            self.set_content(root)
            header = Adw.HeaderBar()
            header.set_title_widget(Adw.WindowTitle(title='Theme Studio Plus!', subtitle='Your desktop, composed by you'))
            root.append(header)
            self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                                   margin_start=24, margin_end=24, margin_top=12, margin_bottom=16)
            root.append(self.content)
            self.search = Gtk.SearchEntry(placeholder_text='Search looks, themes, and icon families…')
            self.search.connect('search-changed', self.filter_items)
            self.content.append(self.search)
            self.stack = Gtk.Stack(vexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE)
            switcher = Gtk.StackSwitcher(stack=self.stack, halign=Gtk.Align.CENTER)
            switcher.add_css_class('studio-tabs')
            tabs = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC,
                                       vscrollbar_policy=Gtk.PolicyType.NEVER)
            tabs.set_child(switcher)
            self.content.append(tabs)
            self.content.append(self.stack)
            self.cards = []
            self.look_flow = self.grid('looks', 'Looks')
            for look in looks():
                box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                              margin_top=8, margin_bottom=8, margin_start=8, margin_end=8)
                box.add_css_class('card')
                box.add_css_class('studio-card')
                picture = Thumbnail(paintable=thumbnail_texture(studio.wallpaper(look)))
                picture.set_can_shrink(True)
                box.append(picture)
                title = Gtk.Label(label=look['name'], xalign=0)
                title.add_css_class('title-3')
                box.append(title)
                details = Gtk.Label(label=f"{look['accent'].title()} · {look['mode']} · 4K wallpaper", xalign=0)
                details.add_css_class('dim-label')
                box.append(details)
                description = Gtk.Label(label=f"Palette preview · {look['theme_family']} / {look['icon_family']}", xalign=0, wrap=True, max_width_chars=30)
                description.add_css_class('caption')
                box.append(description)
                self.button(box, 'Apply Look', lambda item=look: studio.apply_look(item['id']), suggested=True)
                self.look_flow.append(box)
                self.cards.append((box.get_parent(), (look['name'] + ' ' + look['accent'] + ' ' + look['theme_family'] + ' ' + look['icon_family']).lower()))
            self.preset_grid('os', 'OS Look', presets.os_looks(),
                             'Change the desktop layout, window controls, applications, icons and wallpaper. '
                             'GNOME may ask to install extensions.')
            self.preset_grid('plus', 'Plus!', presets.plus_themes(),
                             'Only checked items change. Click a preview to compare the full look in light and dark modes.')
            self.family_cards = {}
            self.bundled_families = set()
            self.family_flows = {}
            for kind, title in [('theme', 'Themes'), ('icons', 'Icons')]:
                flow = self.grid(kind, title)
                self.family_flows[kind] = flow
                for entry in catalog():
                    if entry['kind'] != kind:
                        continue
                    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                                  margin_start=12, margin_end=12, margin_top=12, margin_bottom=12)
                    box.set_size_request(285, -1)
                    box.add_css_class('card')
                    box.add_css_class('studio-card')
                    name = Gtk.Label(label=entry['name'], xalign=0)
                    name.add_css_class('title-3')
                    box.append(name)
                    preview = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
                    preview.set_tooltip_text('Sample assets from the bundled source · colors vary by profile')
                    for path in sorted((presets.MEDIA / 'families').glob(entry['id'] + '_*')):
                        image = Gtk.Image.new_from_file(str(path))
                        image.set_pixel_size(52 if kind == 'icons' else 72)
                        preview.append(image)
                    box.append(preview)
                    link = Gtk.LinkButton(uri='https://github.com/' + entry['repository'], label=entry['repository'])
                    link.set_halign(Gtk.Align.START)
                    box.append(link)
                    keys = list(entry.get('profiles', {'default': []}))
                    labels = ['Standard build' if k == 'default' else k.replace('-', ' ').capitalize() for k in keys]
                    if entry['method'] == 'bundled':
                        self.bundled_families.add(entry['id'])
                        labels = ['Shared icon pack', 'All Plus! folder colors']
                    selector = Gtk.DropDown.new_from_strings(labels)
                    selector.set_tooltip_text('Build options for this family. Choose individual installed variants in Customize.')
                    if len(keys) > 1:
                        box.append(selector)
                    else:
                        box.append(Gtk.Label(label='Standard build' if entry['method'] == 'installer'
                                             else 'All bundled variants', xalign=0))
                    status = Gtk.Label(xalign=0, wrap=True, max_width_chars=30, lines=2)
                    status.set_ellipsize(3)
                    status.add_css_class('caption')
                    box.append(status)
                    install = Gtk.Button(label='Install family')
                    install.add_css_class('suggested-action')

                    def install_clicked(_button, family=entry['id'], options=keys, profiles=selector):
                        profile = options[profiles.get_selected()]
                        replace = family in self.managed_profiles and family not in self.bundled_families

                        def build():
                            if replace and not self.confirm_requirement(
                                    'Replace the managed variants and any local edits in those folders? '
                                    'Your current files are kept if the build fails.',
                                    title='Reinstall this family?', action='Reinstall'):
                                return 'Reinstall cancelled.'
                            return studio.install(family, profile, reinstall=replace)
                        self.perform(build)

                    install.connect('clicked', install_clicked)
                    box.append(install)
                    self.family_cards[entry['id']] = (status, install, keys, labels, selector)
                    flow.append(box)
                    terms = [entry['id'], entry['name'], entry['repository'], *entry.get('aliases', [])]
                    self.cards.append((box.get_parent(), ' '.join(terms).lower()))
            self.managed_profiles = {}
            import terminal_gtk
            terminal_gtk.build(self, studio)
            self.sound_page()
            self.elements()
            self.manage()
            status = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10,
                             margin_start=24, margin_end=24, margin_bottom=16)
            self.spinner = Gtk.Spinner()
            status.append(self.spinner)
            self.message = Gtk.Label(label='Changes stay in your account. A snapshot is saved before every appearance change.',
                                     wrap=True, xalign=0, selectable=True, hexpand=True)
            message_scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                                min_content_height=48, max_content_height=120,
                                                propagate_natural_height=True, hexpand=True)
            message_scroll.set_child(self.message)
            status.append(message_scroll)
            root.append(status)
            self.refresh()

        def preset_grid(self, group, title, items, description):
            page = self.page(group, title)
            header = Gtk.Box(spacing=12)
            header.append(Gtk.Label(label=description, wrap=True, xalign=0, hexpand=True))
            if group == 'plus':
                self.button(header, 'Remove Plus! colors', studio.clear_plus_colors)
            self.button(header, 'Undo last change', lambda: studio.recover(True))
            page.append(header)
            if group == 'plus':
                options = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=False,
                                      min_children_per_line=1, max_children_per_line=len(presets.PLUS_PARTS),
                                      column_spacing=10, halign=Gtk.Align.START)
                self.plus_cards = []
                self.plus_checks = {}
                for part, label in presets.PLUS_PARTS.items():
                    check = Gtk.CheckButton(label=label, active=part != 'shell')
                    if part == 'shell':
                        check.set_tooltip_text('Replace the current GNOME Shell theme via User Themes')
                    if part == 'accent' and not studio.settings.has(INTERFACE, 'accent-color'):
                        check.set_active(False)
                        check.set_sensitive(False)
                        check.set_tooltip_text('Native accent colors require GNOME 47 or newer')
                    self.plus_checks[part] = check
                    check.connect('toggled', self.plus_selection_changed)
                    options.append(check)
                page.append(options)
                audio = Gtk.Box(spacing=10)
                audio.append(Gtk.Label(label='Event sounds'))
                self.plus_sound = Gtk.DropDown.new_from_strings(
                    ['Keep current'] + [v[0] for k, v in sound_themes.PACKS.items() if k != 'local'])
                audio.append(self.plus_sound)
                page.append(audio)
            flow = self.flow()
            page.append(flow)
            for item in items:
                card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9,
                               margin_top=8, margin_bottom=8, margin_start=8, margin_end=8)
                card.add_css_class('card')
                card.add_css_class('studio-card')
                desktop = item if group == 'os' else None
                try:
                    path = item['wallpaper'] if desktop else plus_preview(item, Adw.StyleManager.get_default().get_dark())
                    preview = Thumbnail(paintable=thumbnail_texture(path, desktop))
                    preview.set_can_shrink(True)
                except GLib.Error:
                    # An incomplete media installation must not block recovery
                    # or the other look galleries.
                    preview = Gtk.Image.new_from_icon_name('image-missing-symbolic')
                if desktop:
                    card.append(preview)
                else:
                    zoom = Gtk.Button(child=preview, tooltip_text='View light, dark and wallpaper previews')
                    zoom.add_css_class('flat')
                    zoom.add_css_class('plus-preview')
                    zoom.connect('clicked', self.show_plus_preview, item)
                    card.append(zoom)
                heading = Gtk.Label(label=item['name'], xalign=0)
                heading.add_css_class('title-3')
                card.append(heading)
                details = Gtk.Label(xalign=0, wrap=True, max_width_chars=28)
                if desktop:
                    caption = item['icons'] + (' · Panel + Apps Menu' if item['layout'] == 'panel' else ' · Dash to Dock')
                    preview.set_tooltip_text('Layout illustration · ' + item['gtk'] + ' · User Themes')
                    details.set_markup(f'<span foreground="{item["color"]}">●</span>  {caption}')
                    card.append(details)
                else:
                    caption = item['accent'].title() + ' · Matching icons'
                    light = tint_sample('#fafafa', item['tint'])
                    dark = tint_sample('#27272b', item['tint'])
                    details.set_wrap(False)
                    details.set_tooltip_text('Approximate tint over light and dark surfaces')
                    details.set_markup(f'<span background="{light}" foreground="#222222">   Light   </span>'
                                       f'<span background="{dark}" foreground="#ffffff">   Dark   </span>')
                    samples = Gtk.Box(spacing=12, height_request=38)
                    folder = Gtk.Image.new_from_pixbuf(svg_pixbuf(presets.folder_svg(item), 76, 76))
                    folder.set_pixel_size(38)
                    folder.set_tooltip_text('Win11 folder · ' + item['color'])
                    samples.append(folder)
                    samples.append(details)
                    card.append(samples)
                action = Gtk.Button(label='Apply OS Look' if desktop else 'Apply Plus! theme')
                action.add_css_class('suggested-action')

                def apply_preset(_button, key=item['id']):
                    parts = self.plus_selection() if group == 'plus' else None
                    choices = [None] + [k for k in sound_themes.PACKS if k != 'local']
                    sounds = choices[self.plus_sound.get_selected()] if group == 'plus' else None
                    self.perform(lambda: presets.apply(studio, group, key, parts=parts, sounds=sounds))

                if not desktop:
                    self.plus_cards.append((action, folder, details, samples))
                action.connect('clicked', apply_preset)
                card.append(action)
                flow.append(card)
                terms = ' '.join([title, caption, *item.values()]).lower()
                self.cards.append((card.get_parent(), terms))
            if group == 'plus':
                self.plus_selection_changed()

        def plus_selection(self):
            return {key for key, check in self.plus_checks.items() if check.get_active()}

        def plus_selection_changed(self, *_):
            selected = self.plus_selection()
            label = 'Apply selected' if selected else 'Choose an option above'
            if len(selected) == 1:
                label = 'Apply ' + presets.PLUS_PARTS[next(iter(selected))].lower()
            for button, folder, swatches, samples in self.plus_cards:
                folder.set_visible('icons' in selected)
                swatches.set_visible('tint' in selected)
                samples.set_visible(bool(selected & {'icons', 'tint'}))
                button.set_sensitive(bool(selected))
                button.set_label(label)

        def show_plus_preview(self, _button, item):
            window = Gtk.Window(title=item['name'] + ' · Full look preview', transient_for=self,
                                modal=True, default_width=1024, default_height=650)
            choices = Gtk.DropDown.new_from_strings(['Light', 'Dark', 'Wallpaper'])
            choices.set_selected(int(Adw.StyleManager.get_default().get_dark()))
            header = Gtk.HeaderBar()
            header.set_title_widget(choices)
            window.set_titlebar(header)
            picture = Gtk.Picture(can_shrink=True)
            window.set_child(picture)

            def display(*_):
                index = choices.get_selected()
                path = item['wallpaper'] if index == 2 else plus_preview(item, index == 1)
                picture.set_filename(str(path))

            choices.connect('notify::selected', display)
            display()
            window.present()

        def flow(self):
            return Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                               min_children_per_line=1, max_children_per_line=3,
                               row_spacing=12, column_spacing=12, valign=Gtk.Align.START)

        def grid(self, name, title):
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            flow = self.flow()
            scroll.set_child(flow)
            self.stack.add_titled(scroll, name, title)
            return flow

        def button(self, parent, label, action, suggested=False):
            button = Gtk.Button(label=label)
            if suggested:
                button.add_css_class('suggested-action')
            button.connect('clicked', lambda *_: self.perform(action))
            parent.append(button)
            return button

        def perform(self, action):
            if self.busy:
                return
            self.busy = True
            self.content.set_sensitive(False)
            self.spinner.start()
            self.message.set_label('Working… preparing themes and building sources can take several minutes. Please keep this window open.')

            def worker():
                requirements.dialog.confirm = self.confirm_requirement
                failed = False
                try:
                    message = action()
                except requirements.Cancelled as error:
                    message = str(error)
                except Exception as error:
                    failed = True
                    message = f'Could not complete this operation: {error}'
                GLib.idle_add(self.finished, str(message), failed)

            threading.Thread(target=worker, daemon=False).start()

        def confirm_requirement(self, message, *, title, action):
            # Installation runs on a worker; GTK must stay on the main thread.
            ready = threading.Event()
            accepted = False

            def respond(dialog, response):
                nonlocal accepted
                accepted = response == Gtk.ResponseType.OK
                dialog.destroy()
                ready.set()

            def ask():
                dialog = Gtk.MessageDialog(transient_for=self, modal=True,
                                           text=title, secondary_text=message)
                dialog.add_buttons('Cancel', Gtk.ResponseType.CANCEL,
                                   action, Gtk.ResponseType.OK)
                dialog.connect('response', respond)
                dialog.present()
                return False

            GLib.idle_add(ask)
            ready.wait()
            return accepted

        def finished(self, message, failed=False):
            self.busy = False
            self.content.set_sensitive(True)
            self.spinner.stop()
            self.message.set_label(message)
            self.refresh()
            if failed:
                dialog = Gtk.MessageDialog(transient_for=self, modal=True,
                                           message_type=Gtk.MessageType.ERROR,
                                           buttons=Gtk.ButtonsType.CLOSE, text='Theme Studio Plus!',
                                           secondary_text=message)
                dialog.connect('response', lambda box, _response: box.destroy())
                dialog.present()
            return False

        def filter_items(self, *_):
            query = self.search.get_text().strip().lower()
            for child, text in self.cards:
                child.set_visible(query in text)

        def page(self, name, title):
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=12,
                          margin_bottom=16, margin_start=12, margin_end=12)
            scroll.set_child(box)
            self.stack.add_titled(scroll, name, title)
            return box

        def sound_page(self):
            page = self.page('sounds', 'Sounds')
            page.append(Gtk.Label(label='Login and event sounds', xalign=0, css_classes=['title-1']))
            page.append(Gtk.Label(label='Preview a clip before applying. Unspecified events use the freedesktop '
                                  'defaults. Applications decide which events to play.', wrap=True, xalign=0))
            packs = list(sound_themes.PACKS)
            selector = Gtk.DropDown.new_from_strings([value[0] for value in sound_themes.PACKS.values()])
            page.append(selector)
            directory = Gtk.Entry(text=str(studio.home / 'bin/LegacyCustomSounds'), hexpand=True)
            browse = Gtk.Button(label='Choose folder…')
            row = Gtk.Box(spacing=8)
            row.append(directory)
            row.append(browse)
            page.append(row)
            login = Gtk.DropDown.new_from_strings(['Keep current login behavior', 'Play on login',
                                                  'Remove Studio login sound'])
            page.append(login)
            overrides = {key: {} for key in packs}
            names = list(sound_themes.ALIASES)
            event_choice = Gtk.DropDown.new_from_strings([name.replace('-', ' ').title() for name in names])
            event_choice.set_hexpand(True)
            custom = Gtk.Box(spacing=8)
            custom.append(event_choice)
            assign = Gtk.Button(label='Choose sound…')
            clear = Gtk.Button(label='Reset event')
            custom.append(assign)
            custom.append(clear)
            page.append(custom)
            page.append(Gtk.Label(label='Available events', xalign=0, css_classes=['heading']))
            events = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            page.append(events)

            def refresh(*_):
                key = packs[selector.get_selected()]
                row.set_visible(key == 'local')
                while events.get_first_child():
                    events.remove(events.get_first_child())
                folder = directory.get_text()
                try:
                    clips = sound_themes.selected(key, folder, overrides[key])
                except (OSError, StudioError) as error:
                    events.append(Gtk.Label(label=str(error), wrap=True, xalign=0))
                    return
                for event, path in clips.items():
                    line = Gtk.Box(spacing=12, css_classes=['card', 'studio-card'])
                    line.append(Gtk.Label(label=event.replace('-', ' ').title(), xalign=0, hexpand=True))
                    line.append(Gtk.Label(label=path.name, ellipsize=3, max_width_chars=32, css_classes=['dim-label']))
                    self.button(line, 'Preview', lambda name=event: sound_themes.preview(key, name, folder, overrides[key]))
                    events.append(line)

            def choose(*_):
                dialog = Gtk.FileChooserNative(title='Choose sound folder', transient_for=self,
                                               action=Gtk.FileChooserAction.SELECT_FOLDER)
                def chosen(box, response):
                    if response == Gtk.ResponseType.ACCEPT and box.get_file().get_path():
                        directory.set_text(box.get_file().get_path())
                        refresh()
                    box.destroy()
                dialog.connect('response', chosen)
                dialog.show()

            def assign_clip(*_):
                key = packs[selector.get_selected()]
                event = names[event_choice.get_selected()]
                dialog = Gtk.FileChooserNative(title='Select a WAV or Ogg Vorbis clip', transient_for=self,
                                               action=Gtk.FileChooserAction.OPEN)
                def chosen(box, response):
                    if response == Gtk.ResponseType.ACCEPT and box.get_file().get_path():
                        overrides[key][event] = box.get_file().get_path()
                        refresh()
                    box.destroy()
                dialog.connect('response', chosen)
                dialog.show()

            def clear_clip(*_):
                overrides[packs[selector.get_selected()]].pop(names[event_choice.get_selected()], None)
                refresh()

            assign.connect('clicked', assign_clip)
            clear.connect('clicked', clear_clip)

            def apply_sound(*_):
                key = packs[selector.get_selected()]
                behavior = [None, True, False][login.get_selected()]
                folder = directory.get_text()
                custom_files = overrides[key].copy()
                self.perform(lambda: studio.apply(sounds=key, sound_directory=folder, login=behavior,
                                                  sound_files=custom_files))

            browse.connect('clicked', choose)
            selector.connect('notify::selected', refresh)
            directory.connect('activate', refresh)
            actions = Gtk.Box(spacing=10)
            save = Gtk.Button(label='Apply sound theme', css_classes=['suggested-action'])
            save.connect('clicked', apply_sound)
            actions.append(save)
            self.button(actions, 'Undo last appearance change', lambda: studio.recover(True))
            page.append(actions)
            refresh()

        def elements(self):
            box = self.page('elements', 'Customize')
            label = Gtk.Label(label='Mix installed variants. Blank selections preserve the current setting.', xalign=0, wrap=True)
            box.append(label)
            self.selectors = {}
            for kind, title in [('gtk', 'Applications / GTK'), ('shell', 'GNOME Shell'),
                                ('icons', 'Icon pack'), ('cursor', 'Cursor'), ('mode', 'Appearance'), ('accent', 'Accent')]:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
                row.append(Gtk.Label(label=title, xalign=0, hexpand=True))
                selector = Gtk.DropDown()
                selector.set_size_request(330, -1)
                row.append(selector)
                box.append(row)
                self.selectors[kind] = selector
            wallpaper_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            self.wallpaper = Gtk.Entry(placeholder_text='Optional wallpaper path', hexpand=True)
            wallpaper_row.append(self.wallpaper)
            choose = Gtk.Button(label='Browse…')
            choose.connect('clicked', self.choose_wallpaper)
            wallpaper_row.append(choose)
            box.append(wallpaper_row)
            self.gtk4 = Gtk.CheckButton(label='Apply GTK4 / Libadwaita CSS when available (backs up existing styles)')
            self.gtk4.set_active(True)
            box.append(self.gtk4)
            box.append(Gtk.Label(label='GTK4 overrides affect compatible native apps. Sandboxed apps may keep their own appearance. '
                                       'Shell themes need the User Themes extension; native accents require GNOME 47+.',
                                 wrap=True, xalign=0))
            box.append(Gtk.LinkButton(uri='https://extensions.gnome.org/extension/19/user-themes/',
                                      label='User Themes extension: installation and compatibility'))
            apply_button = Gtk.Button(label='Apply selected elements')
            apply_button.add_css_class('suggested-action')
            apply_button.connect('clicked', self.apply_elements)
            box.append(apply_button)
            self.button(box, 'Refresh installed variants', lambda: 'Installed variants refreshed.')

        def choose_wallpaper(self, *_):
            chooser = Gtk.FileChooserNative(title='Choose wallpaper', transient_for=self,
                                            action=Gtk.FileChooserAction.OPEN, accept_label='Select', cancel_label='Cancel')
            file_filter = Gtk.FileFilter()
            file_filter.set_name('Wallpaper images')
            for pattern in ('*.png', '*.jpg', '*.jpeg', '*.svg', '*.webp'):
                file_filter.add_pattern(pattern)
            chooser.add_filter(file_filter)

            def response(dialog, result):
                if result == Gtk.ResponseType.ACCEPT:
                    file = dialog.get_file()
                    if file and file.get_path():
                        self.wallpaper.set_text(file.get_path())
                dialog.destroy()
            chooser.connect('response', response)
            chooser.show()

        def apply_elements(self, *_):
            values = {}
            for kind, selector in self.selectors.items():
                selected = selector.get_selected_item()
                if selected and selected.get_string() != 'Keep current':
                    value = selected.get_string()
                    values[kind] = '' if kind == 'shell' and value == 'GNOME default' else value
            if self.wallpaper.get_text().strip():
                values['wallpaper'] = self.wallpaper.get_text().strip()
            values['gtk4'] = None if self.gtk4.get_active() else False
            self.perform(lambda: studio.apply(**values))

        def manage(self):
            from gnome_extensions import enable_recovery
            box = self.page('manage', 'Library')
            self.summary = Gtk.Label(xalign=0, wrap=True)
            box.append(self.summary)
            self.managed = Gtk.DropDown()
            box.append(self.managed)
            remove = Gtk.Button(label='Remove selected managed family')
            remove.connect('clicked', self.remove_selected)
            box.append(remove)
            self.saved = Gtk.DropDown()
            box.append(self.saved)
            apply_saved = Gtk.Button(label='Apply saved look (installs missing managed families)')
            apply_saved.connect('clicked', self.apply_saved)
            box.append(apply_saved)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            self.look_name = Gtk.Entry(placeholder_text='my-desktop-look', hexpand=True)
            row.append(self.look_name)
            save = Gtk.Button(label='Save current look')
            save.connect('clicked', lambda *_: self.save_current())
            row.append(save)
            box.append(row)
            self.button(box, 'Undo last appearance change', lambda: studio.recover(True))
            self.button(box, 'Recover interrupted change', studio.recover)
            self.button(box, 'Enable Shell theme recovery after unlock…', lambda: enable_recovery(studio))
            for label, ubuntu in [('Reset to Ubuntu defaults (Yaru)', True), ('Reset to distribution defaults', False)]:
                reset = Gtk.Button(label=label)
                reset.connect('clicked', self.reset_defaults, ubuntu)
                box.append(reset)
            self.button(box, 'Add Theme Studio Plus! to app grid', studio.add_launcher)
            box.append(Gtk.Label(label='Only assets installed by Theme Studio Plus! can be removed. Active themes are protected. '
                                       'Reset sets aside GTK 3 and 4 user styles, including personal CSS. Undo restores them. Installed themes stay available.',
                                 wrap=True, xalign=0))

        def reset_defaults(self, _button, ubuntu):
            from gnome_extensions import desktop_session
            dialog = Gtk.MessageDialog(
                transient_for=self, modal=True,
                text='Reset to Ubuntu defaults?' if ubuntu else 'Reset to distribution defaults?',
                secondary_text='This sets aside personal GTK 3 and 4 styles and clears theme preferences. '
                               'Bookmarks and installed themes stay in place. Undo restores the previous look.')
            dialog.add_buttons('Cancel', Gtk.ResponseType.CANCEL, 'Reset', Gtk.ResponseType.OK)
            nautilus = requirements.system_tool('nautilus') if desktop_session(studio.data) else None
            quit_option = Gtk.CheckButton(label='Also quit Files (closes all windows). Finish transfers first.')
            if nautilus:
                dialog.get_message_area().append(quit_option)

            def respond(box, response):
                close_files = nautilus and quit_option.get_active()
                box.destroy()
                if response != Gtk.ResponseType.OK:
                    return

                def reset():
                    message = studio.reset(ubuntu)
                    if not close_files:
                        return message
                    if not quit_files(nautilus):
                        return 'Could not confirm that Files quit. ' + message
                    return 'Desktop defaults restored. Reopen Files and restart other open apps to use the new styles.'

                self.perform(reset)

            dialog.connect('response', respond)
            dialog.present()

        def save_current(self):
            name = self.look_name.get_text().strip()
            self.perform(lambda: studio.save_look(name))

        def remove_selected(self, *_):
            item = self.managed.get_selected_item()
            if item:
                family = item.get_string()
                self.perform(lambda: studio.uninstall(family))

        def apply_saved(self, *_):
            item = self.saved.get_selected_item()
            if item:
                name = item.get_string()
                self.perform(lambda: studio.apply_look(name))

        def refresh(self):
            try:
                from theme_archives import Library
                inventory = studio.installed()
                bundled_gtk = Library(studio).catalog['gtk']
                for kind, selector in self.selectors.items():
                    current = selector.get_selected_item()
                    current = current.get_string() if current else 'Keep current'
                    options = sorted(inventory[kind]) if kind in inventory else (['light', 'dark'] if kind == 'mode' else list(ACCENTS))
                    if kind == 'gtk':
                        options = sorted(set(options) | set(bundled_gtk))
                    if kind == 'shell':
                        options.insert(0, 'GNOME default')
                    options.insert(0, 'Keep current')
                    selector.set_model(Gtk.StringList.new(options))
                    selector.set_selected(options.index(current) if current in options else 0)
                registry = studio.registry()
                self.managed.set_model(Gtk.StringList.new(sorted(registry)))
                for family, (status, button, keys, labels, selector) in self.family_cards.items():
                    if family == 'win11' and family in self.bundled_families:
                        installed = presets.installed_win11(inventory['icons'])
                        detail = (f'Available in Customize · {installed[0]}' if installed else
                                  'Bundled · install locally without downloading')
                        status.set_label(detail)
                        status.set_tooltip_text(detail)
                        continue
                    record = registry.get(family)
                    button.set_label('Reinstall family' if record else 'Install family')
                    detail = 'Not installed by Studio'
                    if record:
                        profile = record.get('profile', 'default')
                        if profile in keys:
                            if self.managed_profiles.get(family) != profile:
                                selector.set_selected(keys.index(profile))
                            profile = labels[keys.index(profile)]
                        variants = [Path(p) for p in record['paths']]
                        state = 'Installed' if all(p.is_dir() for p in variants) else 'Needs repair'
                        detail = f'{state} · {profile} · ' + ', '.join(p.name for p in variants)
                    status.set_label(detail)
                    status.set_tooltip_text(detail)
                self.managed_profiles = {key: value.get('profile', 'default') for key, value in registry.items()}
                self.saved.set_model(Gtk.StringList.new(sorted(read_json(studio.assets / 'looks.json', {}))))
                self.summary.set_label(f"Installed: {len(inventory['gtk'])} GTK variants · {len(inventory['shell'])} Shell variants · "
                                       f"{len(inventory['icons'])} icon variants · {len(inventory['cursor'])} cursors")
            except Exception as error:
                self.message.set_label(str(error))

    class Application(Adw.Application):
        def __init__(self):
            super().__init__(application_id='org.rtd.ThemeStudio', flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

        def do_activate(self):
            window = self.get_active_window()
            if not window:
                window = Window(self)
            window.present()

    return Application()


def launch(studio):
    create_application(studio).run([])
