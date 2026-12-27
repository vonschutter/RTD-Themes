# RTD Theme Manager

![RTD GNOME Theme Manager banner](Media_files/theme-manager-banner.png)

[Back to Tool Reference](https://github.com/vonschutter/RTD-Core-Admin-Tools/blob/main/docs/TOOLS.md) | [RTD Themes](../../README.md)

## Plus! Themes

Open **RTD Theme Manager** as the logged-in user. On GNOME, choose Classic 95, Warp Station, Solaris, Luna Blue or Midnight. The preview shows the wallpaper; checkboxes select the application theme, icons, Shell, layout, color mode and wallpaper independently. Unchecked settings are left alone. Selecting a look does not change anything until you apply it.

![Plus! gallery](Media_files/main-window.png)

- **Apply selected parts** installs missing bundled GTK and icon assets under the user data directory. Existing installations are reused. It never runs the archive’s installer scripts.
- **Applications** sets the GTK theme and window theme and applies available GTK 4 CSS. All five packs include GTK 4 support, including an RTD companion stylesheet for Luna Blue. Restart open applications. GNOME draws most borders inside the application; apps with custom decorations and sandboxed apps may not follow these styles.
- **Icons** checks named application shortcuts and fills missing icons under the user’s `icons/hicolor` fallback without overwriting existing files. Classic 95 uses the bundled [Chicago95 theme](../../icon/README.md).
- **Shell** uses User Themes. **Layout** selects Dash to Panel for the Windows looks and Dash to Dock for Warp Station and Solaris. It disables competing docks while preserving unrelated extensions. If a compatible extension is missing, RTD downloads it from extensions.gnome.org, verifies its UUID and Shell version and installs it under the user’s XDG data directory. Incompatible local copies are retained in `rtd-extension-backup-*` there. If Shell has not discovered a new extension, log out and back in once. For offline use without those extensions, uncheck both parts or use `--only gtk icons mode wallpaper`.
- **Individual Elements → Save as Plus! theme** writes a named combination under `$XDG_DATA_HOME/rtd-theme-manager/packs` (normally `~/.local/share/rtd-theme-manager/packs`). Keep any personal wallpaper and installed themes available. The gallery reads those files on launch.
- **Undo last theme** restores the last Plus! settings, or recovers an interrupted change. This includes the prior CSS and extension settings. It does not uninstall assets, fallback icons or extensions. Manager and Studio keep separate history. Undo does not cover the older Desktop Profiles or changes made by another application.
- **Open Theme Studio** starts the independent [offline-capable catalog and mixer](../Theme-Studio/README.md). Installed user themes are available in Manager’s selectors after reopening.
- **KDE Plasma** offers to add bundled RTD Global Themes before opening the native settings panel. To install directly use `rtd-theme-manager --install-plasma`.

```bash
rtd-theme-manager --list-packs
rtd-theme-manager --apply-pack classic-95
rtd-theme-manager --apply-pack midnight --only icons wallpaper
rtd-theme-manager --undo-pack
```

## Good For

- Applying every available element from one installed theme.
- Mixing application, Shell, icon, cursor, light or dark preference, and wallpapers from `/opt/rtd/themes/wallpaper`.
- Applying complete RTD desktop profiles with screenshot previews.
- Handing KDE Plasma users to the graphical KDE Global Theme settings module.

## If a component is missing

1. Choose a theme, check the parts you want and select **Apply selected parts**. A wallpaper-only change needs no archive reader.
2. RTD verifies the bundled archive before extracting it. It tries local readers first. Some 7-Zip versions reject links in icon packs; RTD discards the partial output and tries another reader without weakening link protection.
3. If a package is needed, review the proposed installation. Choose **Install and continue** and authorize the package manager. RTD checks that the tool is available and resumes the same operation. The theme itself is applied without sudo. Cancelling leaves the selected parts available to retry.
4. Shell and layout choices use compatible GNOME extensions. RTD checks the installed version, obtains missing compatible extensions for the current user, and prepares their settings schemas. If GNOME cannot load a newly installed extension during this session, log out and back in once.

## Requirements

- A graphical desktop session, Python 3.10+ and PyGObject. Bundled archives use bsdtar, GnomeAutoar or a compatible 7-Zip reader. The GTK 3 gallery uses the same appearance backend as Theme Studio.
- GNOME: `gsettings`, `gnome-shell`, `gnome-extensions`, `glib-compile-schemas`, Python GTK bindings, and themes installed under `~/.themes`, `~/.local/share/themes` or `/usr/share/themes`.
- KDE Plasma: `kcmshell6`, `kcmshell5`, or `systemsettings` for the native Global Theme module.

The launcher uses the polished Python GTK interface when possible. If its GTK
bindings are missing, RTD installs the appropriate native packages for Debian,
Ubuntu, Fedora, Red Hat, and SUSE families. If a repository cannot provide
those bindings, the tool automatically installs and opens a YAD interface,
with Zenity as the final fallback.

Force a compatibility interface for testing or support:

```bash
rtd-theme-manager --yad
rtd-theme-manager --zenity
```

## Quick Start

Run this command as the logged-in desktop user:

```bash
rtd-theme-manager
```

Display built-in help:

```bash
rtd-theme-manager --help
```

Open KDE's native Global Theme settings directly:

```bash
rtd-theme-manager --kde-look-settings
```

Apply a GNOME desktop profile from a script:

```bash
rtd-theme-manager --apply-profile crisp-day
```

## Interface

- **Complete Theme** applies all matching components from one installed theme and can select an RTD wallpaper from `/opt/rtd/themes/wallpaper`.
- **Individual Elements** provides separate selectors for every supported GNOME appearance element.
- **RTD Desktop Profiles** shows a professional screenshot selector for familiar complete profiles and applies them directly.

Available RTD desktop profile IDs:

- `win10-light`
- `win10-dark`
- `mac-bright`
- `mac-dusk`
- `crisp-day`
- `crisp-evening`
- `moca-smooth`
- `distro-reset`

## KDE Plasma Behavior

When `rtd-theme-manager` is launched in a KDE Plasma session, it uses the RTD library desktop detection helper and routes the user to KDE's own Global Theme settings module. The launcher tries these commands in order:

1. `kcmshell6 kcm_lookandfeel`
2. `kcmshell5 kcm_lookandfeel`
3. `systemsettings kcm_lookandfeel`

This is intentional. The GTK theme manager controls GNOME-specific settings such as `gsettings`, GNOME Shell themes, GNOME extensions, and GNOME desktop profiles. Those controls do not apply cleanly to Plasma, so KDE users get the native Plasma UI where installed global themes can be previewed and applied properly.

The same behavior is available explicitly with:

```bash
rtd-theme-manager --kde-look-settings
```

## Switching themes

Full packs and complete application themes restore missing appearance defaults and use right-hand window controls. Selecting individual components leaves unspecified components alone. Distribution Reset now resets appearance only: it preserves keyboard shortcuts, input sources, application folders and other non-theme preferences. Classic header sizing is removed when you change the application theme.

## What It Changes

In GNOME, the tool updates desktop theme and optional wallpaper settings for the current user. RTD desktop profiles may also install theme assets, enable GNOME extensions, adjust panel behavior, and change user appearance settings. When a Shell theme is selected, RTD installs and enables the GNOME User Themes extension when needed. GNOME may require a logout and login before a newly installed extension becomes active.

In KDE Plasma, the tool does not directly write Plasma theme settings. It launches KDE's Global Theme settings module and lets KDE apply Plasma global themes through its supported configuration path.

## Related Tools

- [`rtd-desktop-look-switcher`](../rtd-desktop-look-switcher.mod/README.md) is retained as a compatibility launcher for this manager.
- [`rtd-oem-tweaks`](https://github.com/vonschutter/RTD-Desktop-Admin-Tools/blob/main/modules/rtd-oem-tweaks.mod/README.md) applies selected workstation usability settings.
- [`rtd-gnome-shell-extension-installer`](https://github.com/vonschutter/RTD-Desktop-Admin-Tools/blob/main/modules/gnome-shell-extension-installer.mod/README.md) installs extensions directly.
