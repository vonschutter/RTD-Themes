#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  studio_gtk.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Theme Studio Plus! desktop editor. Run rtd-theme-studio without sudo to preview
#::               and apply looks.
#:: Value:        Review changes to the current account before applying them.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Theme Studio Plus! desktop editor. Run rtd-theme-studio without sudo to preview and apply looks.

Requires GTK 4, Libadwaita, PyGObject and the bundled application artwork.
Use rtd-theme-studio --terminal for the same backend without this window, or
rtd-theme-studio --noninteractive list installed for automation. Confirm host
changes before elevation. Reset confirms before setting aside personal GTK
styles and offers to quit Files; Undo restores the previous appearance.
Plus! previews full desktops and tinted Win11 folders without installation. Check
only the appearance components you want to apply in one undoable change.
Library offers optional live Files styling through nautilus-python. A single
restart loads the extension. Restart Files only after confirming
that transfers are complete; this closes all Files windows and opens Home.
Use Wallpapers to browse or rotate pictures; choose Widget Themes, GNOME Shell
Themes or Icons independently, then Add or Remove to manage families. Library groups saved looks and recovery.
Full Plus! and OS cards pair event sounds with GNOME login audio by default.
Use Sounds to preview, search, replace or reset clips without changing visuals.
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
        """Check whether the requested desktop component is active."""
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
        from gallery_gtk import window_art
        overlay = window_art(desktop['mode'] == 'dark', desktop['color'], desktop=True)
        layer = svg_pixbuf(overlay, pixbuf.get_width(), pixbuf.get_height())
        layer.composite(pixbuf, 0, 0, pixbuf.get_width(), pixbuf.get_height(),
                        0, 0, 1, 1, GdkPixbuf.InterpType.BILINEAR, 255)
    return Gdk.Texture.new_for_pixbuf(pixbuf)


def create_application(studio):
    """Create the GTK application and its window controllers."""
    try:
        import gi
        gi.require_version('Gtk', '4.0')
        gi.require_version('Adw', '1')
        from gi.repository import Adw, Gdk, Gio, GLib, Gtk
        if not Gtk.init_check():
            raise StudioError('No graphical display is available. Use --terminal inside your GNOME session.')
    except (ImportError, ValueError) as error:
        raise StudioError('GTK4 and Libadwaita Python bindings are required. Use --terminal, or install your distribution’s GTK4/Libadwaita introspection packages.') from error

    class Thumbnail(Gtk.Picture):
        # SVG intrinsic dimensions must not force one 3840-pixel-wide FlowBox column.
        def do_measure(self, orientation, for_size):
            """Compute the widget’s size for the available space."""
            if orientation == Gtk.Orientation.HORIZONTAL:
                return (240, 280, -1, -1)
            height = round((for_size if for_size > 0 else 280) * 9 / 16)
            return (height, height, -1, -1)

    class Window(Adw.ApplicationWindow):
        def __init__(self, app):
            """Initialize the editor and its selection models."""
            super().__init__(application=app, title='Theme Studio Plus!', default_width=1240, default_height=820)
            Gtk.IconTheme.get_for_display(self.get_display()).add_search_path(str(presets.MEDIA))
            self.set_icon_name('rtd-theme-studio')
            self.busy = False
            provider = Gtk.CssProvider()
            provider.load_from_data(b'''
                .studio-card { padding: 14px; }
                .plus-preview { padding: 0; }
                .studio-nav row { padding: 10px 12px; }
                .studio-nav separator.section-divider {
                    min-height: 1px; background: alpha(@window_fg_color, .24); opacity: 1;
                }
            ''')
            Gtk.StyleContext.add_provider_for_display(self.get_display(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            self.connect('close-request', lambda *_: self.busy)
            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            self.set_content(root)
            header = Adw.HeaderBar()
            header.set_title_widget(Adw.WindowTitle(title='Theme Studio Plus!'))
            self.sidebar_toggle = Gtk.ToggleButton(icon_name='sidebar-show-symbolic',
                                                   tooltip_text='Show or hide the sidebar', active=True)
            header.pack_start(self.sidebar_toggle)
            root.append(header)
            body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
            self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                                   margin_start=24, margin_end=24, margin_top=12, margin_bottom=16)
            body.append(self.content)
            from gallery_gtk import Wallpapers, Installed
            self.search = Gtk.SearchEntry(placeholder_text='Search looks, themes, icons and wallpapers…')
            self.search.connect('search-changed', self.filter_items)
            # Each page keeps its own content; navigation never rebuilds the window.
            self.event_search = Gtk.SearchEntry(placeholder_text='Find a sound event or clip…')
            searches = Gtk.Stack()
            searches.add_named(self.search, 'looks')
            searches.add_named(self.event_search, 'events')
            heading = Gtk.Box(spacing=16)
            self.page_title = Gtk.Label(xalign=0, hexpand=True, ellipsize=3, css_classes=['title-1'])
            heading.append(self.page_title)
            searches.set_size_request(250, -1)
            heading.append(searches)
            self.content.append(heading)
            self.stack = Gtk.Stack(vexpand=True, hhomogeneous=False, vhomogeneous=False, transition_type=Gtk.StackTransitionType.CROSSFADE)
            self.content.append(self.stack)
            def switch_search(stack, _):
                """Switch the active search context."""
                events = stack.get_visible_child_name() == 'sounds'
                searches.set_visible_child_name('events' if events else 'looks')
                name = stack.get_visible_child_name()
                title = stack.get_page(stack.get_visible_child()).get_title()
                self.page_title.set_label(title)
                self.search.props.placeholder_text = f'Search {title.lower()}…'
                self.navigation.select_row(self.nav_rows[name])
                searches.set_visible(name not in ('manage', 'terminal', 'elements'))
                self.search.set_text('')
                self.filter_items()
                if events:
                    self.event_search.grab_focus()
                elif name == 'wallpapers':
                    self.wallpapers.enter()
            self.cards = []
            self.look_flow = self.grid('looks', 'Looks')

            for look in looks():
                box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                              margin_top=8, margin_bottom=8, margin_start=8, margin_end=8)
                box.add_css_class('card')
                box.add_css_class('studio-card')
                picture = Thumbnail(paintable=thumbnail_texture(studio.wallpaper(look), look))
                picture.set_can_shrink(True)
                box.append(picture)
                line = Gtk.Box(spacing=6)
                line.append(Gtk.Label(label=look['name'], xalign=0, hexpand=True, css_classes=['title-3']))

                for color in (look['color'], '#292b32' if look['mode'] == 'dark' else '#dcdfe8', '#777f95'):
                    swatch = Gtk.Label()
                    swatch.set_markup(f'<span foreground="{color}" size="large">●</span>')
                    line.append(swatch)

                box.append(line)
                details = Gtk.Label(label=f"{look['accent'].title()} · {look['mode']} · 4K wallpaper", xalign=0)
                details.add_css_class('dim-label')
                box.append(details)
                description = Gtk.Label(label=f"Palette preview · {look['theme_family']} / {look['icon_family']}", xalign=0, wrap=True, max_width_chars=30)
                description.add_css_class('caption')
                box.append(description)
                apply_look = self.button(box, 'Apply Look', lambda item=look: studio.apply_look(item['id']), suggested=True)
                apply_look.set_tooltip_text('Set the initial light or dark mode and tint. Prior GTK styles are backed up for Undo.')
                self.look_flow.append(box)
                self.cards.append((box.get_parent(), (look['name'] + ' ' + look['accent'] + ' ' + look['theme_family'] + ' ' + look['icon_family']).lower()))

            self.sound_keys = [None] + [key for key in sound_themes.PACKS if key != 'local']
            self.sound_selectors = {}
            self.sound_rows = {}
            self.preset_grid('os', 'OS Look', presets.os_looks(),
                             'Change the desktop layout, window controls, applications, icons and wallpaper. '
                             'GNOME may ask to install extensions.')
            self.preset_grid('plus', 'Plus!', presets.plus_themes(),
                             'Only checked items change. Click a preview to compare the full look in light and dark modes.')
            self.wallpapers = Wallpapers(self, studio, Thumbnail)
            self.browsers = {}
            self.family_cards = {}
            self.bundled_families = set()

            for kind, title in [('theme', 'Widget Themes'), ('shell', 'GNOME Shell Themes'), ('icons', 'Icons')]:
                browser = Installed(self, studio, kind, title, Thumbnail)
                self.browsers[kind] = browser
                flow = browser.catalog
                # All bundled GTK families also provide Shell styles. Manage the same
                # receipt from either page; applying a variant is independent.
                family_kind = 'theme' if kind == 'shell' else kind

                for entry in catalog():
                    if entry['kind'] != family_kind:
                        continue
                    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                                  margin_start=12, margin_end=12, margin_top=12, margin_bottom=12)
                    box.set_size_request(285, -1)
                    box.add_css_class('card')
                    box.add_css_class('studio-card')
                    name = Gtk.Label(label=entry['name'], xalign=0)
                    name.add_css_class('title-3')
                    box.append(name)
                    if kind != 'icons':
                        sample = svg_pixbuf(browser.sample(entry['name']), 560, 315)
                        box.append(Thumbnail(paintable=Gdk.Texture.new_for_pixbuf(sample),
                                             tooltip_text='Illustration · colors vary by profile'))
                    if kind != 'shell':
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
                        """Handle an installation request from a gallery item."""
                        profile = options[profiles.get_selected()]
                        replace = family in self.managed_profiles and family not in self.bundled_families

                        def build():
                            """Assemble the editor window."""
                            if replace and not self.confirm_requirement(
                                    'Replace the managed variants and any local edits in those folders? '
                                    'Your current files are kept if the build fails.',
                                    title='Reinstall this family?', action='Reinstall'):
                                return 'Reinstall cancelled.'
                            return studio.install(family, profile, reinstall=replace)
                        self.perform(build)

                    install.connect('clicked', install_clicked)
                    box.append(install)
                    remove = Gtk.Button(label='Remove Family…')
                    remove.connect('clicked', lambda _, key=entry['id']: self.remove_family(key))
                    browser.remove[entry['id']] = remove
                    box.append(remove)
                    self.family_cards[kind, entry['id']] = (status, install, keys, labels, selector)
                    flow.append(box)
                    terms = [entry['id'], entry['name'], entry['repository'], *entry.get('aliases', [])]
                    self.cards.append((box.get_parent(), ' '.join(terms).lower()))

            self.managed_profiles = {}
            import terminal_gtk
            terminal_gtk.build(self, studio)
            self.sound_page()
            self.elements()
            self.manage()
            self.build_sidebar(root, body)
            self.stack.connect('notify::visible-child-name', switch_search)
            switch_search(self.stack, None)
            status = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10,
                             margin_start=24, margin_end=24, margin_bottom=16)
            self.spinner = Gtk.Spinner()
            status.append(self.spinner)
            self.message = Gtk.Label(label='Full looks back up and replace GTK overrides. Undo restores the previous appearance.',
                                     wrap=True, xalign=0, selectable=True, hexpand=True)
            message_scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                                min_content_height=48, max_content_height=120,
                                                propagate_natural_height=True, hexpand=True)
            message_scroll.set_child(self.message)
            status.append(message_scroll)
            self.restart = Gtk.Button(label='Restart Files…', visible=False, valign=Gtk.Align.CENTER)
            self.restart.connect('clicked', self.restart_files)
            status.append(self.restart)
            body.append(status)
            self.refresh()

        # Navigation and explicit Files restart

        def build_sidebar(self, root, body):
            """Create the appearance category navigation."""
            icons = {'looks': 'applications-graphics-symbolic', 'os': 'computer-symbolic',
                     'plus': 'starred-symbolic', 'wallpapers': 'preferences-desktop-wallpaper-symbolic',
                     'theme': 'color-select-symbolic', 'shell': 'preferences-desktop-display-symbolic',
                     'icons': 'view-grid-symbolic',
                     'terminal': 'utilities-terminal-symbolic', 'sounds': 'audio-volume-high-symbolic',
                     'elements': 'preferences-system-symbolic', 'manage': 'folder-saved-search-symbolic'}
            self.navigation = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE,
                                          css_classes=['navigation-sidebar', 'studio-nav'])
            self.nav_rows = {}

            for page in self.stack.get_pages():
                name = page.get_name()
                row = Gtk.ListBoxRow()
                line = Gtk.Box(spacing=13)
                line.append(Gtk.Image(icon_name=icons[name], pixel_size=18))
                line.append(Gtk.Label(label=page.get_title(), xalign=0))
                row.set_child(line)
                self.nav_rows[name] = row
                self.navigation.append(row)

            # ListBox parents and maps row headers only through its header callback.
            def divide(row, before):
                """Separate related groups of controls."""
                if before and row in (self.nav_rows['wallpapers'], self.nav_rows['elements']):
                    if not row.get_header():
                        row.set_header(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL,
                                                     margin_top=8, margin_bottom=8, margin_start=12, margin_end=12,
                                                     css_classes=['section-divider']))
                else:
                    row.set_header(None)

            self.navigation.set_header_func(divide)
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_width=214)
            scroll.set_child(self.navigation)
            if hasattr(Adw, 'OverlaySplitView'):
                self.split = Adw.OverlaySplitView(sidebar=scroll, content=body, min_sidebar_width=220,
                                                  max_sidebar_width=246, sidebar_width_fraction=.2)
                root.append(self.split)
                self.set_size_request(620, 560)
                narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse('max-width: 960px'))
                narrow.add_setter(self.split, 'collapsed', True)
                narrow.add_setter(self.terminal_columns, 'orientation', Gtk.Orientation.VERTICAL)
                narrow.add_setter(self.terminal_columns, 'homogeneous', False)
                self.add_breakpoint(narrow)
                # Keep a rooted focus target while the overlay takes focus,
                # even if a gallery just replaced its last focused thumbnail.
                def focus_toggle(toggle, _):
                    """Move focus to the selected control."""
                    if toggle.get_active() and self.split.get_collapsed():
                        toggle.grab_focus()

                self.sidebar_toggle.connect('notify::active', focus_toggle)
                target, prop = self.split, 'show-sidebar'
            else:
                # Libadwaita before 1.4 has no overlay split view.
                target = Gtk.Revealer(child=scroll, transition_type=Gtk.RevealerTransitionType.SLIDE_RIGHT)
                panes = Gtk.Box(vexpand=True)
                panes.append(target)
                panes.append(body)
                root.append(panes)
                prop = 'reveal-child'
            from gi.repository import GObject
            self.sidebar_toggle.bind_property('active', target, prop,
                GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE)

            def activate(_list, row):
                """Activate the requested editor page."""
                self.stack.set_visible_child_name(next(k for k, v in self.nav_rows.items() if v == row))
                if hasattr(self, 'split') and self.split.get_collapsed():
                    self.split.set_show_sidebar(False)

            self.navigation.connect('row-activated', activate)

        def restart_files(self, _button):
            """Offer to restart Files after a style change."""
            def restart():
                """Restart the selected desktop component."""
                executable = requirements.system_tool('nautilus')
                if not executable:
                    raise StudioError('Files is not installed. Reopen your file manager to reload the theme.')
                if not self.confirm_requirement('This closes all Files windows and opens Home. Finish any file '
                                                'transfers first.', title='Restart Files?', action='Restart Files'):
                    return 'Files left open. Quit it when ready to reload the new styles.'
                if not quit_files(executable):
                    raise StudioError('Files is still running. Finish transfers and quit it manually.')
                Gio.Subprocess.new([executable, '--new-window', str(studio.home)], Gio.SubprocessFlags.NONE)
                return 'Files restarted with the new styles.'
            self.perform(restart)

        def style_version(self):
            """Identify the style version shown in the editor."""
            try:
                status = (studio.config / 'gtk-4.0/gtk.css').lstat()
                return status.st_ino, status.st_mtime_ns
            except OSError:
                return None

        # OS Look and Plus! cards

        def preset_grid(self, group, title, items, description):
            """Build the selectable preset preview grid."""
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
            if group == 'os':
                self.os_sound = Gtk.CheckButton(label='Sound theme', active=True)
                self.os_sound.connect('toggled', lambda *_: self.update_pairings('os'))
                audio.append(self.os_sound)
            selector = Gtk.DropDown.new_from_strings(
                ['Match each theme'] + [sound_themes.PACKS[key][0] for key in self.sound_keys[1:]])
            selector.set_enable_search(True)
            self.sound_selectors[group] = selector
            self.sound_rows[group] = []
            selector.connect('notify::selected', lambda *_: self.update_pairings(group))
            audio.append(selector)
            audio.append(Gtk.Label(label='Includes login and desktop events. Uncheck to keep current sounds.',
                                   wrap=True, xalign=0, css_classes=['dim-label']))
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
                    path = (presets.MEDIA / 'os-previews' / (item['id'] + '.png') if desktop else
                            plus_preview(item, Adw.StyleManager.get_default().get_dark()))
                    preview = Thumbnail(paintable=thumbnail_texture(path if path.is_file() else item['wallpaper']))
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
                    preview.set_tooltip_text('GNOME desktop example · ' + item['gtk'] + ' · Files and Shell')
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
                sound_row = Gtk.Box(spacing=6)
                play = Gtk.Button.new_from_icon_name('media-playback-start-symbolic')
                play.add_css_class('flat')
                play.set_tooltip_text('Preview login sound')
                sound_name = Gtk.Label(xalign=0, ellipsize=3, max_width_chars=26, hexpand=True)
                sound_name.add_css_class('heading')
                sound_row.append(play)
                sound_row.append(sound_name)
                card.append(sound_row)
                self.sound_rows[group].append((sound_row, sound_name, item['sounds']))

                def preview_login(_button, paired=item['sounds']):
                    """Preview the chosen login sound."""
                    key = self.sound_keys[selector.get_selected()] or paired
                    self.perform(lambda: sound_themes.preview(key), preview=True)

                play.connect('clicked', preview_login)
                action = Gtk.Button(label='Apply OS Look' if desktop else 'Apply Plus! theme')
                action.add_css_class('suggested-action')

                def apply_preset(_button, key=item['id']):
                    """Submit the selected preset for activation."""
                    parts = self.plus_selection() if group == 'plus' else None
                    enabled = 'sounds' in parts if parts is not None else self.os_sound.get_active()
                    sounds = self.sound_keys[selector.get_selected()] if enabled else False
                    self.perform(lambda: presets.apply(studio, group, key, parts=parts, sounds=sounds))

                if not desktop:
                    self.plus_cards.append((action, folder, details, samples))
                action.connect('clicked', apply_preset)
                card.append(action)
                flow.append(card)
                terms = ' '.join([title, caption, sound_themes.PACKS[item['sounds']][0], *item.values()]).lower()
                self.cards.append((card.get_parent(), terms))

            if group == 'plus':
                self.plus_selection_changed()
            else:
                self.update_pairings(group)

        def update_pairings(self, group):
            """Refresh compatible options for the current theme."""
            enabled = self.os_sound.get_active() if group == 'os' else 'sounds' in self.plus_selection()
            selector = self.sound_selectors[group]
            selector.set_sensitive(enabled)
            override = self.sound_keys[selector.get_selected()]

            for row, label, paired in self.sound_rows[group]:
                row.set_visible(enabled)
                label.set_label(sound_themes.PACKS[override or paired][0])

        def plus_selection(self):
            """Collect the selected Plus! appearance elements."""
            return {key for key, check in self.plus_checks.items() if check.get_active()}

        def plus_selection_changed(self, *_):
            """Update the preview after a Plus! selection changes."""
            selected = self.plus_selection()
            self.update_pairings('plus')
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
            """Show the chosen Plus! style before applying it."""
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
                """Load the selected wallpaper or palette preview."""
                index = choices.get_selected()
                path = item['wallpaper'] if index == 2 else plus_preview(item, index == 1)
                picture.set_filename(str(path))

            choices.connect('notify::selected', display)
            display()
            window.present()

        def flow(self):
            """Lay out wrapping gallery content."""
            return Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                               min_children_per_line=1, max_children_per_line=3,
                               row_spacing=12, column_spacing=12, valign=Gtk.Align.START)

        def grid(self, name, title):
            """Create a grid of related controls."""
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC)
            flow = self.flow()
            scroll.set_child(flow)
            self.stack.add_titled(scroll, name, title)
            return flow

        def button(self, parent, label, action, suggested=False):
            """Create an action button and connect its handler."""
            button = Gtk.Button(label=label)
            if suggested:
                button.add_css_class('suggested-action')
            button.connect('clicked', lambda *_: self.perform(action))
            parent.append(button)
            return button

        # Worker dispatch, consent and completion on the GTK thread

        def perform(self, action, *, preview=False):
            """Run an appearance change without blocking the editor."""
            if self.busy:
                return
            self.busy = True
            self.previous_style = self.style_version()
            self.content.set_sensitive(False)
            self.navigation.set_sensitive(False)
            self.restart.set_sensitive(False)
            self.spinner.start()
            self.message.set_label('Playing preview…' if preview else
                                   'Preparing your selection… Please keep this window open.')

            def worker():
                """Perform the requested operation on the worker thread."""
                requirements.dialog.confirm = self.confirm_requirement
                failed = False
                try:
                    message = action()
                except requirements.Cancelled as error:
                    message = str(error)
                except Exception as error:
                    failed = True
                    message = f'Could not complete this operation: {error}'
                GLib.idle_add(self.finished, str(message), failed, preview)

            threading.Thread(target=worker, daemon=False).start()

        def confirm_requirement(self, message, *, title, action):
            """Ask before provisioning a missing requirement."""
            # Installation runs on a worker; GTK must stay on the main thread.
            ready = threading.Event()
            accepted = False

            def respond(dialog, response):
                """Return the user’s decision to the waiting operation."""
                nonlocal accepted
                accepted = response == Gtk.ResponseType.OK
                dialog.destroy()
                ready.set()

            def ask():
                """Display a confirmation prompt."""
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

        def finished(self, message, failed=False, preview=False):
            """Restore the controls and display the operation result."""
            self.busy = False
            self.content.set_sensitive(True)
            self.navigation.set_sensitive(True)
            self.restart.set_sensitive(True)
            if not failed and not preview:
                self.restart.set_visible(self.previous_style != self.style_version()
                                         and bool(requirements.system_tool('nautilus')))
            self.spinner.stop()
            self.message.set_label(message)
            if not preview:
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
            """Filter visible choices by search text."""
            query = self.search.get_text().strip().lower()
            name = self.stack.get_visible_child_name()
            if name == 'wallpapers':
                self.wallpapers.turn(0, reset=True)
            elif name in self.browsers and not self.browsers[name].toggle.get_active():
                self.browsers[name].render()

            for child, text in self.cards:
                child.set_visible(query in text)

        def page(self, name, title):
            """Build a page for an appearance category."""
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=12,
                          margin_bottom=16, margin_start=12, margin_end=12)
            scroll.set_child(box)
            self.stack.add_titled(scroll, name, title)
            return box

        # Sound sets, event previews and personal overrides

        def sound_page(self):
            """Build the sound scheme and event editor."""
            # Keep controls and actions visible while scrolling the event list.
            page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_start=12,
                           margin_end=12, margin_top=8, margin_bottom=8)
            self.stack.add_titled(page, 'sounds', 'Sounds')
            title = Gtk.Box(spacing=12)
            title.append(Gtk.Label(label='Desktop sounds', xalign=0, hexpand=True, css_classes=['title-1']))
            current = Gtk.Label(xalign=1, wrap=True, css_classes=['dim-label'])
            title.append(current)
            page.append(title)

            packs = list(sound_themes.PACKS)
            selector = Gtk.DropDown.new_from_strings([value[0] for value in sound_themes.PACKS.values()])
            selector.set_enable_search(True)
            selector.set_hexpand(True)
            selector.set_tooltip_text('Choose a sound theme or a custom folder')
            login = Gtk.DropDown.new_from_strings(['Keep login setting', 'Play on login', 'Remove login sound'])
            login.set_selected(1)
            choices = Gtk.Box(spacing=10)
            choices.append(selector)
            choices.append(login)
            page.append(choices)
            paired = Gtk.Label(xalign=0, wrap=True, css_classes=['dim-label'])
            page.append(paired)
            directory = Gtk.Entry(text=str(studio.home / 'bin/LegacyCustomSounds'), hexpand=True)
            browse = Gtk.Button(label='Choose folder…')
            custom = Gtk.Box(spacing=8)
            custom.append(directory)
            custom.append(browse)
            page.append(custom)

            filters = Gtk.Box(spacing=8)
            search = self.event_search
            groups = ['All events', 'Session', 'Windows', 'Alerts', 'Controls', 'Devices', 'Edited']
            category = Gtk.DropDown.new_from_strings(groups)
            count = Gtk.Label(css_classes=['dim-label'])
            filters.append(Gtk.Label(label='Event assignments', xalign=0, hexpand=True, css_classes=['heading']))
            filters.append(category)
            filters.append(count)
            page.append(filters)
            scroll = Gtk.ScrolledWindow(vexpand=True, min_content_height=120,
                                       hscrollbar_policy=Gtk.PolicyType.NEVER)
            events = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=['boxed-list'])
            scroll.set_child(events)
            page.append(scroll)
            actions = Gtk.Box(spacing=10)
            self.button(actions, 'System defaults', lambda: sound_themes.reset(studio))
            self.button(actions, 'Undo last change', lambda: studio.recover(True))
            actions.append(Gtk.Box(hexpand=True))
            save = Gtk.Button(label='Apply sound theme', css_classes=['suggested-action'])
            actions.append(save)
            page.append(actions)
            overrides = {key: {} for key in packs}
            rows = []
            last_active = None

            titles = {
                'desktop-login': 'Sign in', 'desktop-logout': 'Sign out',
                'window-new': 'Open window', 'window-close': 'Close window',
                'window-minimized': 'Minimize', 'window-maximized': 'Maximize',
                'window-unminimized': 'Restore from minimized', 'window-unmaximized': 'Restore from maximized',
                'menu-popup': 'Open menu', 'menu-click': 'Choose menu item', 'menu-popdown': 'Close menu',
                'dialog-critical': 'Critical stop', 'dialog-program-error': 'Program error',
                'trash-empty': 'Empty trash', 'bell-terminal': 'Terminal bell',
            }

            def section(event):
                """Group controls under a section heading."""
                prefix = event.partition('-')[0]
                if prefix in ('desktop', 'service'):
                    return 'Session'
                if prefix == 'window':
                    return 'Windows'
                if prefix in ('dialog', 'message', 'alarm', 'bell', 'notification', 'complete'):
                    return 'Alerts'
                if prefix in ('device', 'battery', 'network', 'power', 'audio', 'phone', 'camera', 'screen'):
                    return 'Devices'
                return 'Controls'

            def filter_events(*_):
                """Restrict the event list to matching names."""
                text = search.get_text().strip().casefold()
                choice = groups[category.get_selected()]
                shown = 0

                for widget, event, terms, edited in rows:
                    match = choice in ('All events', section(event)) or (choice == 'Edited' and edited)
                    widget.set_visible(match and text in terms)
                    shown += int(widget.get_visible())

                count.set_label(f'{shown} of {len(rows)}' if shown or not rows else 'No matching events')
                scroll.get_vadjustment().set_value(0)

            def refresh(*_):
                """Refresh available clips and current event choices."""
                key = packs[selector.get_selected()]
                custom.set_visible(key == 'local')
                names = [item['name'] for item in presets.plus_themes() if item['sounds'] == key]
                names += [item['name'].split(' · ')[0] for item in presets.os_looks()
                          if item['mode'] == 'light' and item['sounds'] == key]
                paired.set_label('Paired with ' + ' · '.join(names) if names else
                                 'Choose an event to customize. Other sounds follow system defaults.')
                rows.clear()

                while events.get_first_child():
                    events.remove(events.get_first_child())

                folder = directory.get_text()
                try:
                    clips = sound_themes.selected(key, folder, overrides[key])
                except (OSError, StudioError) as error:
                    events.append(Gtk.Label(label=str(error), wrap=True, xalign=0))
                    save.set_sensitive(False)
                    filter_events()
                    return
                save.set_sensitive(True)

                for event in sound_themes.ALIASES:
                    path = clips.get(event)
                    edited = event in overrides[key]
                    line = Gtk.Box(spacing=10, margin_top=5, margin_bottom=5,
                                   margin_start=12, margin_end=12)
                    play = Gtk.Button.new_from_icon_name('media-playback-start-symbolic')
                    play.add_css_class('flat')
                    play.set_sensitive(bool(path))
                    play.set_tooltip_text('Preview ' + event)
                    play.connect('clicked', lambda _b, clip=path: self.perform(
                        lambda: sound_themes.preview_file(clip), preview=True))
                    line.append(play)
                    label = Gtk.Label(label=titles.get(event, event.replace('-', ' ').capitalize()),
                                      xalign=0, hexpand=True)
                    label.set_tooltip_text(event)
                    line.append(label)
                    filename = path.name if path else 'System fallback'
                    detail = Gtk.Label(label=filename, ellipsize=3, max_width_chars=38, xalign=1)
                    detail.add_css_class('accent' if edited else 'dim-label')
                    detail.set_tooltip_text(str(path) if path else filename)
                    line.append(detail)

                    for icon, hint, callback in (
                        ('document-open-symbolic', 'Choose WAV or Ogg Vorbis clip', assign_clip),
                        ('edit-undo-symbolic', 'Reset this event', clear_clip)):
                        button = Gtk.Button.new_from_icon_name(icon)
                        button.set_tooltip_text(hint)
                        button.add_css_class('flat')
                        button.connect('clicked', callback, key, event)
                        button.set_sensitive(edited or callback != clear_clip)
                        line.append(button)

                    events.append(line)
                    terms = ' '.join((event, event.replace('-', ' '), label.get_text(), filename)).casefold()
                    rows.append((line.get_parent(), event, terms, edited))

                filter_events()

            def choose(*_):
                """Open a local audio chooser."""
                dialog = Gtk.FileChooserNative(title='Choose sound folder', transient_for=self,
                                               action=Gtk.FileChooserAction.SELECT_FOLDER)
                def chosen(box, response):
                    """Read the chosen audio file."""
                    if response == Gtk.ResponseType.ACCEPT and box.get_file().get_path():
                        directory.set_text(box.get_file().get_path())
                        refresh()
                    box.destroy()
                dialog.connect('response', chosen)
                dialog.show()

            def assign_clip(_button, key, event):
                """Associate a clip with the selected event."""
                dialog = Gtk.FileChooserNative(title='Select a WAV or Ogg Vorbis clip', transient_for=self,
                                               action=Gtk.FileChooserAction.OPEN)
                def chosen(box, response):
                    """Accept a file selection for the current event."""
                    if response == Gtk.ResponseType.ACCEPT and box.get_file().get_path():
                        overrides[key][event] = box.get_file().get_path()
                        refresh()
                    box.destroy()
                dialog.connect('response', chosen)
                dialog.show()

            def clear_clip(_button, key, event):
                """Remove the custom event assignment."""
                overrides[key].pop(event, None)
                refresh()

            def apply_sound(*_):
                """Activate the selected sound scheme."""
                key = packs[selector.get_selected()]
                behavior = [None, True, False][login.get_selected()]
                folder = directory.get_text()
                custom_files = overrides[key].copy()
                self.perform(lambda: studio.apply(sounds=key, sound_directory=folder, login=behavior,
                                                  sound_files=custom_files))

            def update_active():
                """Update active markers after an appearance change."""
                nonlocal last_active
                active = sound_themes.active(studio)
                name = sound_themes.PACKS[active[0]][0] if active else 'System'
                at_login = (studio.config / 'autostart/rtd-studio-sound.desktop').is_file()
                enabled = (studio.settings.has(sound_themes.SCHEMA, 'event-sounds')
                           and studio.settings.get(sound_themes.SCHEMA, 'event-sounds') == 'true')
                current.set_label(f"{name}  ·  Events {'on' if enabled else 'off'}  ·  Login {'on' if at_login else 'off'}")
                if active and active != last_active:
                    key, stereo = active
                    # Reopening Sounds must preview the actual applied overrides,
                    # not a stale draft left over from an earlier visual theme.
                    if key != 'local':
                        originals = sound_themes.clips(key)
                        overrides[key] = sound_themes.applied_overrides(stereo, originals)
                    login.set_selected(1 if at_login else 2)
                    if selector.get_selected() == packs.index(key):
                        refresh()
                    else:
                        selector.set_selected(packs.index(key))
                last_active = active

            self.update_sound_status = update_active
            browse.connect('clicked', choose)
            search.connect('search-changed', filter_events)
            category.connect('notify::selected', filter_events)
            selector.connect('notify::selected', refresh)
            directory.connect('activate', refresh)
            save.connect('clicked', apply_sound)
            refresh()

        # Customize: independent appearance components

        def elements(self):
            """Build controls for individual desktop elements."""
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
            """Open the background image picker."""
            chooser = Gtk.FileChooserNative(title='Choose wallpaper', transient_for=self,
                                            action=Gtk.FileChooserAction.OPEN, accept_label='Select', cancel_label='Cancel')
            file_filter = Gtk.FileFilter()
            file_filter.set_name('Wallpaper images')

            for pattern in ('*.png', '*.jpg', '*.jpeg', '*.svg', '*.webp'):
                file_filter.add_pattern(pattern)

            chooser.add_filter(file_filter)

            def response(dialog, result):
                """Handle the wallpaper chooser response."""
                if result == Gtk.ResponseType.ACCEPT:
                    file = dialog.get_file()
                    if file and file.get_path():
                        self.wallpaper.set_text(file.get_path())
                dialog.destroy()
            chooser.connect('response', response)
            chooser.show()

        def apply_elements(self, *_):
            """Submit the selected desktop element changes."""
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

        # Library: saved looks, recovery and installed families

        def manage(self):
            """Build installed asset management controls."""
            from gnome_extensions import enable_recovery
            from desktop import live_files
            box = self.page('manage', 'Library')
            clamp = Adw.Clamp(maximum_size=760)
            groups = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
            clamp.set_child(groups)
            box.append(clamp)

            def group(title):
                """Group related installed assets."""
                section = Adw.PreferencesGroup(title=title)
                groups.append(section)
                return section

            def row(section, title, subtitle, *controls):
                """Build an entry for a managed asset."""
                item = Adw.ActionRow(title=title, subtitle=subtitle)

                for widget in controls:
                    widget.set_valign(Gtk.Align.CENTER)
                    item.add_suffix(widget)

                section.add(item)
                return item

            def action(label, callback):
                """Connect an asset action to its handler."""
                button = Gtk.Button(label=label)
                button.connect('clicked', callback)
                return button

            saved = group('Saved Looks')
            self.look_name = Gtk.Entry(placeholder_text='my-desktop-look', width_chars=17,
                                       tooltip_text='Lowercase letters, digits and hyphens')
            save = action('Save', lambda *_: self.save_current())
            save.add_css_class('suggested-action')
            self.look_name.connect('activate', lambda *_: self.save_current())
            row(saved, 'Save Current Look', 'Give this combination a short name.', self.look_name, save)
            self.saved = Gtk.DropDown(enable_search=True)
            self.apply_saved_button = action('Apply', self.apply_saved)
            self.saved_row = row(saved, 'Apply a Saved Look', '', self.saved, self.apply_saved_button)
            integration = group('GNOME Files')
            self.live_files_button = action('Enable…', lambda *_: self.perform(
                lambda: live_files(studio, 'off' if live_files(studio, 'status') == 'on' else 'on')))
            self.live_files_row = row(integration, 'Live Theme Updates', '', self.live_files_button)
            recovery = group('Undo &amp; Recovery')
            self.undo_button = action('Undo', lambda *_: self.perform(lambda: studio.recover(True)))
            self.recover_button = action('Recover', lambda *_: self.perform(studio.recover))
            row(recovery, 'Last Appearance Change', 'Terminal changes have their own Undo.', self.undo_button)
            row(recovery, 'Interrupted Change', 'Restore the last incomplete operation.', self.recover_button)
            row(recovery, 'Shell Theme After Unlock', 'Restore the chosen Shell theme when needed.',
                action('Enable…', lambda *_: self.perform(lambda: enable_recovery(studio))))
            library = group('Installed Families')
            self.summary = Gtk.Label(xalign=0, wrap=True, css_classes=['dim-label'])
            library.add(self.summary)
            self.managed = Gtk.DropDown(enable_search=True)
            self.remove_button = action('Remove…', self.remove_selected)
            row(library, 'Remove a Family', 'Only inactive families installed by Studio.', self.managed, self.remove_button)
            row(library, 'Theme Studio Plus!', 'Add a personal shortcut to the app grid.',
                action('Add Shortcut', lambda *_: self.perform(studio.add_launcher)))
            defaults = group('Reset Appearance')

            for label, ubuntu in [('Distribution Defaults', False), ('Ubuntu Defaults (Yaru)', True)]:
                row(defaults, label, 'Back up personal GTK styles and reset preferences.',
                    action('Reset…', lambda button, u=ubuntu: self.reset_defaults(button, u)))

        def remove_family(self, family):
            """Request removal of an installed family."""
            def remove():
                """Remove the confirmed selection."""
                if self.confirm_requirement('This removes the entire family, including any widget and Shell variants and local edits. '
                                            'Active themes are protected.', title=f'Remove {family}?', action='Remove'):
                    return studio.uninstall(family)
                return 'Removal cancelled.'
            self.perform(remove)

        def reset_defaults(self, _button, ubuntu):
            """Offer to restore the saved desktop defaults."""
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
                """Handle the reset confirmation."""
                close_files = nautilus and quit_option.get_active()
                box.destroy()
                if response != Gtk.ResponseType.OK:
                    return

                def reset():
                    """Restore the previous desktop settings."""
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
            """Prompt for a name for the current look."""
            name = self.look_name.get_text().strip()
            def save():
                """Save the named look after confirmation."""
                if name in read_json(studio.assets / 'looks.json', {}) and not self.confirm_requirement(
                        'The previously saved combination will be replaced.', title=f'Replace {name}?', action='Replace'):
                    return 'Save cancelled.'
                return studio.save_look(name)
            self.perform(save)

        def remove_selected(self, *_):
            """Delete the selected saved look."""
            item = self.managed.get_selected_item()
            if item:
                family = item.get_string()
                self.remove_family(family)

        def apply_saved(self, *_):
            """Activate the selected saved look."""
            item = self.saved.get_selected_item()
            if item:
                name = item.get_string()
                self.perform(lambda: studio.apply_look(name))

        def refresh(self):
            """Refresh visible choices after an operation."""
            try:
                from theme_archives import Library
                self.update_sound_status()
                from desktop import live_files
                enabled = live_files(studio, 'status') == 'on'
                self.live_files_button.set_label('Disable…' if enabled else 'Enable…')
                self.live_files_row.set_subtitle('Enabled for your account. Restart Files once after setup.' if enabled
                    else 'Apply Studio styles in open Files windows without closing them.')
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

                for browser in self.browsers.values():
                    browser.update(inventory, registry)

                self.managed.set_model(Gtk.StringList.new(sorted(registry)))
                self.remove_button.set_sensitive(bool(registry))
                self.undo_button.set_sensitive((studio.state / 'last.json').is_file())
                self.recover_button.set_sensitive((studio.state / 'pending.json').is_file())

                for (_, family), (status, button, keys, labels, selector) in self.family_cards.items():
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
                names = sorted(read_json(studio.assets / 'looks.json', {}))
                self.saved.set_model(Gtk.StringList.new(names))
                if self.look_name.get_text() in names:
                    self.saved.set_selected(names.index(self.look_name.get_text()))
                self.apply_saved_button.set_sensitive(bool(names))
                self.saved.set_visible(bool(names))
                self.managed.set_visible(bool(registry))
                self.saved_row.set_subtitle('Restore appearance and missing families' if names else
                                            'Save your first look above to use it here.')
                self.summary.set_label(f"Installed: {len(inventory['gtk'])} GTK variants · {len(inventory['shell'])} Shell variants · "
                                       f"{len(inventory['icons'])} icon variants · {len(inventory['cursor'])} cursors")
            except Exception as error:
                self.message.set_label(str(error))

    class Application(Adw.Application):
        def __init__(self):
            """Initialize the application instance."""
            super().__init__(application_id='org.rtd.ThemeStudio', flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

        def do_activate(self):
            """Present the active editor window."""
            window = self.get_active_window()
            if not window:
                window = Window(self)
            window.present()

    return Application()


def launch(studio):
    """Start the GTK application loop."""
    create_application(studio).run([])
