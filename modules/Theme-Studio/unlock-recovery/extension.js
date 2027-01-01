// SPDX-License-Identifier: GPL-3.0-or-later
//:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
//  extension.js // Linux
// Author(s):    RTD team
// Version:      1
//
// Purpose:      Check the selected GNOME Shell stylesheet once after unlocking.
// Value:        Recover the active theme without changing the lock screen or saved preferences.
// Usage:        Enable through Theme Studio in a supported GNOME user session.
// Examples:     gnome-extensions info shell-recovery@rtd-themes
// Dependencies: GJS, GNOME Shell and the User Themes extension.
//:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const USER_THEMES = 'user-theme@gnome-shell-extensions.gcampax.github.com';

export default class ShellRecovery extends Extension {
    enable() {
        // GNOME disables user-mode extensions before showing the unlock
        // dialog. Do nothing at login or when enabled from Extensions.
        if (!this._returning)
            return;
        this._returning = false;
        this._timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1500, () => {
            this._timer = 0;
            this._checkTheme();
            return GLib.SOURCE_REMOVE;
        });
    }

    disable() {
        // Remember a lock transition and cancel any outstanding check.
        this._returning = Main.sessionMode.isLocked;
        if (this._timer) {
            GLib.Source.remove(this._timer);
            this._timer = 0;
        }
    }

    _checkTheme() {
        // Restore only the current selection, and only if Shell lost its stylesheet.
        const loader = Main.extensionManager.lookup(USER_THEMES);
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter || loader?.state !== 1)
            return;
        // Read User Themes' current selection, never an old RTD snapshot.
        const name = loader.stateObj.getSettings().get_string('name');
        if (!name || name.includes('/') || name === '..' || name === '.')
            return;
        const system = GLib.get_system_data_dirs();
        const dirs = [GLib.build_filenamev([GLib.get_home_dir(), '.themes']),
            ...[GLib.get_user_data_dir(), ...system].map(d => GLib.build_filenamev([d, 'themes']))];
        const paths = dirs.map(d => GLib.build_filenamev([d, name, 'gnome-shell', 'gnome-shell.css']));
        paths.push(...system.map(d => GLib.build_filenamev([d, 'gnome-shell', 'theme', name + '.css'])));
        const path = paths.find(p => GLib.file_test(p, GLib.FileTest.IS_REGULAR));
        if (!path)
            return;
        const current = St.ThemeContext.get_for_stage(global.stage).get_theme().application_stylesheet;
        if (current?.equal(Gio.File.new_for_path(path)))
            return;
        const previous = Main.getThemeStylesheet();
        try {
            Main.setThemeStylesheet(path);
            Main.loadTheme();
            console.log('RTD: restored the User Themes stylesheet after unlock');
        } catch (error) {
            Main.setThemeStylesheet(previous?.get_path() ?? null);
            console.error(error);
        }
    }
}
