# RTD local theme packs

[RTD Themes](../../README.md) · [Theme Studio](../Theme-Studio/README.md) · [Desktop screenshots](../../doc/GALLERY.md) · [RTD command reference](https://github.com/vonschutter/RTD-Core-Admin-Tools/blob/main/docs/TOOLS.md)

For the six OS layouts, the 18 Plus! palettes and terminal styling, use [RTD Theme Studio](../Theme-Studio/README.md). This page covers the legacy local packs and workstation profiles.

From a checkout, run `./plus-themes.sh --manager` as your desktop user. GNOME opens a four-tab window. [KDE Plasma](#kde-plasma-behavior) opens its own Global Theme settings instead.

## Plus! Themes

![Classic 95 selected with Applications, Icons, Color mode and Wallpaper checked](Media_files/main-window.png)

1. Select a pack on the left. The picture previews the **wallpaper**. Nothing changes until you apply.
2. Check the parts you want. In the example above, Classic 95 changes the applications, icons, color mode and wallpaper, but **Shell** and **Layout** are unchecked. Your current panel or dock stays in place.
3. Click **Apply selected parts**. Review any missing requirements and reopen applications to pick up GTK styles.
4. **Undo last theme** restores the last local appearance change or recovers an interrupted one. It leaves installed assets in place. Studio desktop changes, Studio terminal changes and legacy desktop profiles have separate controls.

### Included packs

| Pack and command ID | Applications and Shell | Icons | Layout if selected |
| --- | --- | --- | --- |
| Classic 95 · `classic-95` | Windows 95 | [Chicago95](../../icon/README.md) | Dash to Panel |
| Warp Station · `warp-station` | OS/2 Warp 4 | Arc | Dash to Dock |
| Solaris · `solaris` | Solaris 9 | Arc | Dash to Dock |
| Luna Blue · `luna-blue` | Windows XP Luna | Windows 10 | Dash to Panel |
| Midnight · `midnight` | Windows 10 Dark | Flatery Dark | Dash to Panel |

**Applications** sets the GTK and window themes, including available GTK 4 styles. Luna Blue has an RTD GTK 4 companion stylesheet. Classic looks use compact header bars. **Icons** checks named shortcuts and adds missing fallback icons without replacing existing files. **Color mode** changes the light or dark preference. **Wallpaper** alone needs neither an archive reader nor a GNOME extension.

**Shell** uses User Themes. **Layout** switches between the panel and dock extensions, avoiding competing docks. Studio uses the same extension setup. Missing extensions may require a download and GNOME confirmation. For an offline change without extension setup, leave **Shell** and **Layout** unchecked.

### Command examples

```bash
./plus-themes.sh --list-packs
./plus-themes.sh --apply-pack classic-95 --only gtk icons mode wallpaper
./plus-themes.sh --undo-pack
```

Omit `--only` to apply the entire pack. The available component names are `gtk`, `icons`, `cursor`, `shell`, `layout`, `mode` and `wallpaper`; a pack only supplies the parts it contains. The five built-in packs do not set a cursor. You can include one in a personal pack.

## Complete Theme and Individual Elements

| [Complete Theme](Media_files/complete.png) | [Individual Elements](Media_files/elements.png) |
| --- | --- |
| [![Orchis Light selected with Applications and Shell listed as available](Media_files/complete.png)](Media_files/complete.png) | [![Individual selectors for Orchis Light, Tela, Adwaita, color mode and wallpaper](Media_files/elements.png)](Media_files/elements.png) |

**Complete Theme** matches installed components by name. Check **Available components**, optionally turn on **Use RTD wallpaper**, then click **Apply Complete Theme**. A full application theme can reset missing appearance components to their defaults and put window controls on the right. Use individual selections when you need to keep a particular component.

**Individual Elements** starts with your current choices where available. Select application and Shell themes independently, mix icons and a cursor, set a color preference or turn on **Change wallpaper**. Click **Apply Selected Elements** to use the combination now.

To reuse the combination, click **Save as Plus! theme…**, enter a unique name and click **Save**. The window returns to **Plus! Themes** with the new entry selected. The pack records component names and the optional wallpaper path, not copies of those files. Use `./plus-themes.sh --list-packs` to see the IDs of your saved packs.

## RTD Desktop Profiles

![The current RTD Desktop Profiles selector with Mac OS Bright highlighted](Media_files/profiles.png)

These are the older workstation profiles from RTD Core. Their preview pictures are examples from those profiles, not the current [Studio OS Look desktops](../../doc/GALLERY.md#os-look). Choose a profile and click **Apply Selected Profile**. Profiles can also change panel behavior, extensions and other workstation preferences. The pack Undo button does not reverse those changes.

| Profile | ID |
| --- | --- |
| Windows 10 Light Mode / Dark Mode | `win10-light` / `win10-dark` |
| Mac OS Bright / Dusk | `mac-bright` / `mac-dusk` |
| Crisp Day / Evening | `crisp-day` / `crisp-evening` |
| Moca Smooth | `moca-smooth` |
| Distribution Reset | `distro-reset` |

For example, `./plus-themes.sh --manager --apply-profile crisp-day` applies Crisp Day. **Distribution Reset** restores appearance defaults rather than clearing all GNOME settings. It keeps keyboard shortcuts, input sources and categorized app folders. It is not a full restoration of every earlier workstation preference.

## KDE Plasma behavior

The launcher offers to install the bundled RTD Global Themes before opening **System Settings → Global Theme**. Choose **RTD Crisp**, **RTD Windows 11 Light** or **RTD Windows 11 Dark** there. Installing the themes does not select one for you.

```bash
./plus-themes.sh --install-plasma
./plus-themes.sh --manager --kde-look-settings
```

The first command adds the files for your account. The second opens the native settings panel using `kcmshell6`, `kcmshell5` or `systemsettings`. The GNOME theme controls do not write Plasma settings.

## Requirements and troubleshooting

- **GNOME:** Python 3.10+, PyGObject, GTK 3 bindings and GSettings. Shell and layout changes also need GNOME Shell and compatible extensions. Use the logged-in user account, not sudo.
- **Missing tools:** The launcher checks local capabilities first. Review any proposed package changes. **Install and continue** authorizes package installation, rechecks the requirement and resumes the same selection. Cancelling leaves the selection available to retry.
- **Archive errors:** The installer verifies the [pack catalog](../Theme-Studio/packs.json) checksum, then tries bsdtar, GnomeAutoar and supported 7-Zip readers. It discards partial extractions and never runs a bundled pack’s installer scripts. A checksum mismatch requires a clean copy of the archive.
- **Theme missing from a selector:** Check `~/.themes`, `~/.local/share/themes` or `/usr/share/themes` and the corresponding icon directories. Reopen the window after installing a family in Studio.
- **Appearance did not change:** Restart open applications. If GNOME reports an inactive extension, check the Extensions app. An updated extension may require one sign-out and sign-in.
- **Compatibility dialogs:** Use `./plus-themes.sh --manager --yad` or `./plus-themes.sh --manager --zenity` for the simplified dialog interface. Run `./plus-themes.sh --manager --help` for additional command options.

The [Desktop Look Switcher](../rtd-desktop-look-switcher.mod/README.md) command remains available for existing shortcuts and scripts.
