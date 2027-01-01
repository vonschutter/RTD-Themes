#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  terminal_gtk.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Theme Studio terminal editor, with stacked controls on narrow displays.
#:: Value:        Preview prompt and palette combinations before saving.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Theme Studio terminal editor, with stacked controls on narrow displays.

Run rtd-theme-studio and choose Terminal to preview colors, fonts and prompts.
GTK4 and PyGObject are required. The worker applies only explicit user choices;
package installation and elevation require confirmation. For unattended use
run rtd-theme-studio --noninteractive list terminal or apply-terminal instead.
"""
from gi.repository import Gdk, GLib, Gtk
import terminal_assets as assets
import terminal_themes as themes
from studio import StudioError


def hex_color(button):
    """Format a palette entry as a hexadecimal color."""
    color = button.get_rgba()
    return '#' + ''.join(f'{round(c * 255):02x}' for c in (color.red, color.green, color.blue))


def titus_preview(choice, bg, cursor, has_glyphs):
    """Render the Titus prompt sample."""
    left, right = themes.TITUS[choice]
    join = ''
    if not has_glyphs:
        # A fresh desktop may not have Powerline glyphs until Apply.
        left, right = ('◖', '◗') if choice == 'titus-rounded' else ('◀', '▶')
        join = '▶'
    clock = GLib.DateTime.new_now_local().format('%H:%M')
    colors = ('#3B4252', '#434C5E', '#4C566A', '#86BBD8', '#06969A', '#33658A')

    def line(path, git='', runtime=''):
        """Build a line of terminal preview content."""
        values = ('alex ', f' {path} ', git, runtime, '', f' {clock} ')
        result = f'<span foreground="{colors[0]}">{left}</span>'

        for color, following, value in zip(colors, (*colors[1:], bg), values):
            result += f'<span background="{color}">{value}</span>'
            cap = right if color == colors[-1] else join
            result += f'<span foreground="{color}" background="{following}">{cap}</span>'

        return result

    repo = line('~/src', '  main +1 ' if has_glyphs else ' main +1 ',
                '  v22 ' if has_glyphs else ' Node v22 ')
    return line('~') + ' cd src\n\n' + repo + f' <span foreground="{cursor}">█</span>'


def build(window, studio):
    """Assemble the terminal editor controls."""
    page = window.page('terminal', 'Terminal')
    heading = Gtk.Box(spacing=10)
    title = Gtk.Label(label='Terminal appearance', xalign=0, hexpand=True)
    title.add_css_class('title-2')
    heading.append(title)
    window.button(heading, 'Undo terminal change', lambda: themes.undo(studio))
    page.append(heading)
    window.terminal_columns = split = Gtk.Box(spacing=24, homogeneous=True)
    page.append(split)
    options = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    split.append(options)
    split.append(right)

    def dropdown(title, labels):
        """Create a selector for the available presets."""
        row = Gtk.Box(spacing=10)
        row.append(Gtk.Label(label=title, xalign=0, hexpand=True))
        selector = Gtk.DropDown.new_from_strings(labels)
        selector.set_size_request(250, -1)
        row.append(selector)
        options.append(row)
        return selector

    terminals = themes.targets()
    target = dropdown('Terminal', [themes.TARGETS[key] for key in terminals])
    palettes = list(themes.PALETTES) + [None]
    palette = dropdown('Colors', ['GNOME Dark' if key == 'gnome-dark' else
                                  key.title() if key else 'Keep current' for key in palettes])
    shells = list(themes.SHELLS)
    shell = dropdown('Shell', [s.title() for s in shells])
    shell.set_selected(shells.index(themes.default_shell()))
    prompts = list(themes.PROMPTS)
    prompt = dropdown('Prompt', list(themes.PROMPTS.values()))
    font = dropdown('Font', ['Keep current'])
    font.set_enable_search(True)
    font_keys = [None]
    available = set()
    sizes = Gtk.Box(spacing=10)
    sizes.append(Gtk.Label(label='Font size', xalign=0, hexpand=True))
    size = Gtk.SpinButton.new_with_range(6, 48, 1)
    size.set_value(12)
    sizes.append(size)
    options.append(sizes)
    note = Gtk.Label(xalign=0, wrap=True, max_width_chars=42)
    note.add_css_class('dim-label')
    options.append(note)

    preview = Gtk.Label(xalign=0, yalign=.5, height_request=146, hexpand=True, selectable=True)
    preview.add_css_class('monospace')
    style = Gtk.CssProvider()
    preview.get_style_context().add_provider(style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    right.append(preview)
    colors = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    right.append(colors)
    buttons = []

    def swatch(row, name):
        """Render a palette color sample."""
        button = Gtk.ColorButton(title=name, use_alpha=False, hexpand=True)
        button.set_tooltip_text(name)
        buttons.append(button)
        row.append(button)

    basic = Gtk.Box(spacing=6)
    colors.append(basic)

    for label in ('Background', 'Text', 'Cursor'):
        basic.append(Gtk.Label(label=label))
        swatch(basic, label)

    legend = Gtk.Box(spacing=8)
    legend.append(Gtk.Label(label='ANSI colors  ·  normal and bright', xalign=0, hexpand=True))
    restore = Gtk.Button(label='Reset colors')
    restore.add_css_class('flat')
    legend.append(restore)
    colors.append(legend)

    for group in range(2):
        row = Gtk.Box(spacing=4, homogeneous=True)
        colors.append(row)

        for i, name in enumerate(('Black', 'Red', 'Green', 'Yellow', 'Blue', 'Magenta', 'Cyan', 'White')):
            swatch(row, ('Bright ' if group else '') + name)

    def update(*_):
        """Refresh the preview from the current controls."""
        portable = terminals[target.get_selected()] == 'portable'
        font.set_sensitive(not portable)
        size.set_sensitive(not portable and font.get_selected() not in (0, Gtk.INVALID_LIST_POSITION))
        is_ptyxis = terminals[target.get_selected()] == 'ptyxis'
        scope = ('Shell colors require an OSC-compatible terminal. Set its font in the terminal itself.' if portable else
                 'Uses the default profile. Ptyxis shares its font across profiles.' if is_ptyxis else
                 'Changes only the default terminal profile.')
        note.set_label(scope + ' Prompts affect new interactive ' + shells[shell.get_selected()].title() + ' sessions.')
        bg, fg, cursor, *ansi = [hex_color(b) for b in buttons]
        style.load_from_data(f'label {{ background-color: {bg}; color: {fg}; padding: 18px; border-radius: 12px; }}'.encode())
        def paint(index, text):
            """Draw the terminal preview."""
            return f'<span foreground="{ansi[index]}">{text}</span>'
        choice = prompts[prompt.get_selected()]
        if choice in themes.TITUS:
            sample = titus_preview(choice, bg, cursor, any('Nerd Font' in name for name in available))
        else:
            user = paint(2, 'alex@studio') + ' ' if choice in ('starship', 'classic') else ''
            branch = ' ' + paint(5, 'git:main') + '\n' if choice == 'starship' else ' '
            symbol = '❯' if choice in ('starship', 'compact') else ('%' if shell.get_selected() else '$')
            line = user + paint(4, '~/Projects') + branch + paint(2, symbol)
            sample = (line + ' ls\n' + paint(6, 'documents/') + '    ' + paint(3, 'README.md') +
                      '\n' + line + f' <span foreground="{cursor}">▌</span>')
        if size.get_sensitive():
            chosen = font_keys[font.get_selected()]
            family = GLib.markup_escape_text(assets.FAMILIES.get(chosen, chosen))
            points = min(16, size.get_value_as_int())
            sample = f'<span font_family="{family}" size="{points * 1024}">{sample}</span>'
        preview.set_markup(sample)

    def load_palette(*_):
        """Populate the controls with a saved palette."""
        key = palettes[palette.get_selected()]
        colors.set_sensitive(key is not None)
        if key:

            for button, value in zip(buttons, themes.PALETTES[key]):
                color = Gdk.RGBA()
                color.parse(value)
                button.set_rgba(color)

        update()

    def select_prompt(*_):
        """Update the chosen shell prompt."""
        if prompts[prompt.get_selected()] in themes.TITUS:
            palette.set_selected(palettes.index('gnome-dark'))
            font.set_selected(font_keys.index('droid-regular'))
            size.set_value(10)
        update()

    def apply(_button):
        """Apply the terminal settings through Studio."""
        selection = dict(target=terminals[target.get_selected()], shell=shells[shell.get_selected()],
                         prompt=prompts[prompt.get_selected()], size=size.get_value_as_int(),
                         font=font_keys[font.get_selected()] if font.get_sensitive() else None,
                         colors=[hex_color(b) for b in buttons] if colors.get_sensitive() else None)
        window.perform(lambda: themes.apply(studio, **selection))

    submit = Gtk.Button(label='Apply terminal theme')
    submit.add_css_class('suggested-action')
    submit.connect('clicked', apply)
    options.append(submit)
    page.append(Gtk.Separator())
    font_title = Gtk.Label(label='Install fonts', xalign=0)
    font_title.add_css_class('title-3')
    page.append(font_title)
    install_row = Gtk.Box(spacing=12)
    page.append(install_row)
    catalog = ['bundled', *assets.FAMILIES, 'microsoft-core']
    picker = Gtk.DropDown(hexpand=True, enable_search=True)
    install_row.append(picker)
    install = Gtk.Button(label='Install…')
    install_row.append(install)
    info = Gtk.Label(wrap=True, xalign=0, max_width_chars=100)
    info.add_css_class('dim-label')
    page.append(info)

    def explain(*_):
        """Show guidance for the selected terminal option."""
        if picker.get_selected() == Gtk.INVALID_LIST_POSITION:
            return
        key = catalog[picker.get_selected()]
        if key == 'microsoft-core':
            info.set_label('Debian/Ubuntu only. Installs Core Fonts for the Web system-wide. '
                           'Review the Microsoft licence and administrator prompt in the terminal.')
        elif key == 'bundled' or key in assets.LOCAL_FILES:
            info.set_label('Uses RTD’s local Nerd Fonts archive. Existing families are reused. '
                           'Only missing fonts are installed for your account.')
        else:
            info.set_label('Downloads verified files from GitHub for your account. '
                           'Installed fonts remain available after Undo.')

    def refresh_fonts(selected=None):
        """Rebuild the list of available fonts."""
        nonlocal available
        try:
            available = assets.installed_fonts(mono=True)
        except (OSError, StudioError):
            available = set()
        keys = [None, *assets.FAMILIES, *sorted(available - set(assets.FAMILIES.values()), key=str.casefold)]
        labels = ['Keep current'] + [assets.FAMILIES.get(k, k) for k in keys[1:]]
        font_keys[:] = keys
        font.set_model(Gtk.StringList.new(labels))
        font.set_selected(keys.index(selected) if selected in keys else 0)
        choices = ['All 10 bundled Nerd Font families']

        for k, family in assets.FAMILIES.items():
            source = 'Bundled' if k in assets.LOCAL_FILES else 'Online'
            choices.append(f'{family}  ·  {"Installed" if family in available else source}')

        choices.append('Microsoft Core Fonts  ·  System package')
        old = picker.get_selected()
        picker.set_model(Gtk.StringList.new(choices))
        picker.set_selected(old if old < len(choices) else 0)
        explain()
        update()
        return False

    def install_selected(_button):
        """Provision the selected font or prompt dependency."""
        key = catalog[picker.get_selected()]
        selected = font_keys[font.get_selected()]
        def action():
            """Dispatch a terminal editor action."""
            message = assets.install_font(studio, key)
            choice = key if key in assets.FAMILIES else ('Courier New' if key == 'microsoft-core' else selected)
            GLib.idle_add(refresh_fonts, choice)
            return message
        window.perform(action)

    size.connect('value-changed', update)
    restore.connect('clicked', load_palette)
    install.connect('clicked', install_selected)
    picker.connect('notify::selected', explain)
    palette.connect('notify::selected', load_palette)
    prompt.connect('notify::selected', select_prompt)

    for selector in (target, shell, font):
        selector.connect('notify::selected', update)

    for button in buttons:
        button.connect('color-set', update)

    load_palette()
    refresh_fonts()
