#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  rtd_live_files.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Optional per-account GTK 4 style refresh for GNOME Files (Nautilus 43+).
#:: Value:        Refresh open windows without restarting the desktop session.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Optional per-account GTK 4 style refresh for GNOME Files (Nautilus 43+).

Enable in Theme Studio → Library or run rtd-theme-studio live-files on.
Restart Files once for nautilus-python to load this extension. It watches
Studio transactions and swaps one CSS provider after Apply, Undo or recovery.
GNOME handles native light/dark and accent changes. It never prompts, installs software, restarts
a process or writes desktop settings. Use live-files off to remove the link.
Requires nautilus-python 4, PyGObject, GTK 4 and Gio inside the Files process.
"""
from pathlib import Path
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
        """Initialize tracking for the current Files windows."""
        self.state = Path(GLib.get_user_state_dir()) / 'rtd-theme-studio'
        self.css = Path(GLib.get_user_config_dir()) / 'gtk-4.0/gtk.css'
        self.display = Gdk.Display.get_default()
        self.provider = None
        self.loaded = None
        self.timeout = 0
        self.monitor = Gio.File.new_for_path(str(self.state)).monitor_directory(
            Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.monitor.connect('changed', self.changed)
        app = Gio.Application.get_default()
        if isinstance(app, Gtk.Application):
            app.connect('window-added', self.attach)

            for window in app.get_windows():
                self.attach(app, window)

        # GTK now handles light/dark and accent changes natively. Never
        # paint a second, fixed-mode palette over the current stylesheet.
        self.schedule()

    @staticmethod
    def attach(_app, window):
        """Connect a window to appearance notifications."""
        # Exclude the GTK startup copy even after a reset removes our live layer.
        window.add_css_class('rtd-live-files')

    def changed(self, _monitor, file, other, _event):
        """Handle a managed style change."""
        if not any(f and f.get_basename() in ('pending.json', 'last.json') for f in (file, other)):
            return
        self.schedule()

    def schedule(self, *_):
        """Coalesce refresh requests on the main loop."""
        if self.timeout:
            GLib.source_remove(self.timeout)
        self.timeout = GLib.timeout_add(150, self.refresh)

    def refresh(self):
        """Reload managed styles for the active Files session."""
        self.timeout = 0
        if (self.state / 'pending.json').exists():
            return False
        try:
            replacement = None
            signature = None
            if self.css.is_file() and not self.css.is_symlink():
                data = self.css.read_bytes()
                if data.startswith(b'/* RTD Theme Studio */') or b'/* RTD Plus! highlight */' in data:
                    signature = self.css.stat().st_mtime_ns
                    if signature == self.loaded:
                        return False
                    replacement = Gtk.CssProvider()
                    if data.startswith(b'/* RTD Theme Studio */\n/* RTD Look:') and b'@import' not in data:
                        replacement.load_from_data(data.replace(b'window:not(.rtd-live-files)', b'window.rtd-live-files'))
                    else:
                        replacement.load_from_path(str(self.css))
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
        """Initialize the Files extension."""
        super().__init__()
        if RTDLiveFiles.watcher is None:
            try:
                RTDLiveFiles.watcher = LiveStyles()
            except (OSError, ImportError, GLib.Error) as error:
                logging.warning('Cannot watch Theme Studio changes: %s', error)

    def get_file_items(self, files):
        """Provide the file-selection menu integration."""
        return []

    def get_background_items(self, current_folder):
        """Provide the folder background menu integration."""
        return []
