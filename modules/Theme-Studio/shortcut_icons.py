#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  shortcut_icons.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Supply last-resort desktop icons without rewriting launchers or theme trees.
#:: Value:        Preserve launcher artwork supplied by applications.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Supply last-resort desktop icons without rewriting launchers or theme trees."""
from pathlib import Path
import re
import shutil

# Public freedesktop names used by RTD's Core and Desktop launchers. Some
# distributions ship these only as symbolic icons or under a new app ID.
ALIASES = {
    'drive-removable-media': ['drive-removable-media-usb'],
    'drive-harddisk': ['org.gnome.DiskUtility'],
    'computer': ['preferences-desktop-display'],
    'system-software-install': ['org.gnome.Software'],
    'applications-system': ['org.gnome.SystemMonitor'],
    'preferences-desktop-theme': ['preferences-desktop-appearance'],
    'preferences-desktop': ['org.gnome.Settings', 'preferences-desktop-display'],
    'applications-games': [],
    'system-run': ['application-x-executable'],
    'utilities-terminal': ['org.gnome.Console', 'org.gnome.Terminal', 'org.gnome.Ptyxis'],
    'system-file-manager': ['org.gnome.Nautilus'],
    'system-software-update': ['org.gnome.Software', 'software-update-available'],
    'variety': ['preferences-desktop-wallpaper'],
}


def install_fallbacks(studio, theme):
    """Supply icons only for shortcuts lacking usable artwork."""
    import gi
    try:
        gi.require_version('Gtk', '4.0')
    except ValueError:
        try:
            gi.require_version('Gtk', '3.0')
        except ValueError:
            return  # Gio-only terminal installation
    from gi.repository import Gio, Gtk

    def lookup(source, name):
        """Look up the current icon for a shortcut."""
        if Gtk.get_major_version() == 4:
            icon = source.lookup_icon(name, None, 128, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags(0))
            return icon.get_file().get_path() if icon.get_file() else None
        icon = source.lookup_icon(name, 128, 0)
        return icon.get_filename() if icon else None

    inventory = studio.installed()['icons']
    sources = []

    for family in dict.fromkeys([theme, 'Yaru', 'Adwaita', 'breeze']):
        if family in inventory:
            source = Gtk.IconTheme.new()
            if Gtk.get_major_version() == 4:
                source.set_theme_name(family)
            else:
                source.set_custom_theme(family)
            sources.append(source)

    if not sources:
        return
    aliases = dict(ALIASES)

    for app in Gio.AppInfo.get_all():
        icon = app.get_icon()
        if isinstance(icon, Gio.ThemedIcon):
            name = icon.get_names()[0]
            if name not in aliases and app.get_id():
                aliases[name] = [app.get_id().removesuffix('.desktop')]

    for name, alternatives in aliases.items():
        if not re.fullmatch(r'[\w.-]+', name) or sources[0].has_icon(name):
            continue
        choices = [name, *alternatives]
        choices += [candidate + '-symbolic' for candidate in choices]
        path = next((lookup(source, candidate) for candidate in choices
                     for source in sources if source.has_icon(candidate)), None)
        if not path or not Path(path).is_file() or Path(path).suffix not in ('.png', '.svg'):
            continue
        size = 'scalable' if path.endswith('.svg') else '128x128'
        target = studio.safe(studio.data / 'icons/hicolor' / size / 'apps' / (name + Path(path).suffix))
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(path, 'rb') as original, target.open('xb') as copy:
                shutil.copyfileobj(original, copy)
        except FileExistsError:
            pass
