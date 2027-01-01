"""Optional per-account GTK 4 style refresh for GNOME Files (Nautilus 43+).

Enable in Theme Studio → Library or run rtd-theme-studio live-files on.
Restart Files once for nautilus-python to load this extension. It watches
Studio transactions and GNOME appearance settings, swapping one CSS provider
after Apply, Undo or recovery. It never prompts, installs software, restarts
a process or writes desktop settings. Use live-files off to remove the link.
Requires nautilus-python 4, PyGObject, GTK 4 and Gio inside the Files process.
"""
from pathlib import Path
import importlib.util
import logging

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
try:
    gi.require_version('Nautilus', '4.1')
except ValueError:
    gi.require_version('Nautilus', '4.0')
from gi.repository import Gdk, Gio, GLib, GObject, Gtk, Nautilus


class LiveStyles:
    def __init__(self):
        self.state = Path(GLib.get_user_state_dir()) / 'rtd-theme-studio'
        self.css = Path(GLib.get_user_config_dir()) / 'gtk-4.0/gtk.css'
        self.display = Gdk.Display.get_default()
        self.provider = None
        self.loaded = None
        self.timeout = 0
        self.monitor = Gio.File.new_for_path(str(self.state)).monitor_directory(
            Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.monitor.connect('changed', self.changed)
        # Import only the adjacent, pure stylesheet renderer, never Studio's
        # entry point or arbitrary modules from the file manager's search path.
        source = Path(__file__).resolve().with_name('gtk4_styles.py')
        spec = importlib.util.spec_from_file_location('rtd_gtk4_styles', source)
        self.styles = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.styles)
        self.settings = Gio.Settings.new('org.gnome.desktop.interface')
        for key in ('color-scheme', 'accent-color'):
            if self.settings.props.settings_schema.has_key(key):
                self.settings.connect('changed::' + key, self.schedule)
        self.schedule()

    def changed(self, _monitor, file, other, _event):
        if not any(f and f.get_basename() in ('pending.json', 'last.json') for f in (file, other)):
            return
        self.schedule()

    def schedule(self, *_):
        if self.timeout:
            GLib.source_remove(self.timeout)
        self.timeout = GLib.timeout_add(150, self.refresh)

    def refresh(self):
        self.timeout = 0
        if (self.state / 'pending.json').exists():
            return False
        try:
            replacement = None
            signature = None
            if self.css.is_file() and not self.css.is_symlink():
                data = self.css.read_text()
                if data.startswith(self.styles.MARKER) or self.styles.PLUS_START in data:
                    def preference(key):
                        if self.settings.props.settings_schema.has_key(key):
                            return self.settings.get_string(key)
                        return None

                    scheme, accent = preference('color-scheme'), preference('accent-color')
                    signature = (self.css.stat().st_mtime_ns, scheme, accent)
                    if signature == self.loaded:
                        return False
                    palette = self.styles.live_palette(data, scheme, accent)
                    # Import by URI so family assets resolve relative to the original file.
                    replacement = Gtk.CssProvider()
                    css = f'@import url("{self.css.as_uri()}");\n' + palette
                    replacement.load_from_data(css.encode())
                    Gtk.StyleContext.add_provider_for_display(
                        self.display, replacement, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
            if self.provider is not None:
                Gtk.StyleContext.remove_provider_for_display(self.display, self.provider)
            self.provider = replacement
            self.loaded = signature
        except (OSError, ValueError, GLib.Error) as error:
            logging.warning('Cannot refresh Theme Studio styles: %s', error)
        return False


class RTDLiveFiles(GObject.GObject, Nautilus.MenuProvider):
    """Nautilus instantiates providers at startup. Do not add any menu items."""
    watcher = None

    def __init__(self):
        super().__init__()
        if RTDLiveFiles.watcher is None:
            try:
                RTDLiveFiles.watcher = LiveStyles()
            except (OSError, ImportError, GLib.Error) as error:
                logging.warning('Cannot watch Theme Studio changes: %s', error)

    def get_file_items(self, files):
        return []

    def get_background_items(self, current_folder):
        return []
