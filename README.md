# Theme Studio Plus! for GNOME

Give GNOME a familiar taskbar, switch to a Mac-style dock, or keep your layout and change just the colors. **Theme Studio Plus!** lets you preview a style, choose what changes and undo the last change from one window.

[Install RTD Themes](#install-rtd-themes) · [Step-by-step guide](doc/README.md) · [Screenshot gallery](doc/GALLERY.md) · [Update](#getting-started)

[![Falling Leaves applied to Mac Dark: Files has orange folders on the left, while Studio shows the selected Icons, Window tint and Wallpaper options on the right.](doc/image/guide/falling-leaves-desktop.png)](doc/image/guide/falling-leaves-desktop.png)

*Falling Leaves on Mac Dark: the dock and window controls stay put while the wallpaper, window tint and folders change. [Try Falling Leaves](doc/README.md#falling-leaves) or [compare the desktop before and after](doc/GALLERY.md#keep-the-layout-change-the-colors).*

## What would you like to change?

| [Windows 95 Classic · Light](doc/README.md#os-look-and-plus) | [Mac · Dark](doc/README.md#os-look-and-plus) |
| --- | --- |
| [![Square window controls, Chicago95 folders and a silver taskbar with the categorized Apps menu open](doc/image/guide/classic-menu.png)](doc/image/guide/classic-menu.png) | [![Blue folders in Files, three window buttons on the left and a centered dock over the Mojave night wallpaper](modules/Theme-Studio/Media_files/os-previews/mac-dark.png)](modules/Theme-Studio/Media_files/os-previews/mac-dark.png) |

- **Start with a complete desktop.** Pick one of [30 coordinated Looks](doc/README.md#looks), or choose Windows 95 Classic, Windows 10 or Mac in [light or dark mode](doc/GALLERY.md#os-look).
- **Keep your layout.** Use [Plus!](doc/README.md#plus-palettes) to pick individual parts of 19 palettes. Change [widgets, the GNOME panel or icons](doc/README.md#widget-themes-gnome-shell-themes-and-icons) independently.
- **Rotate your backgrounds.** [Combine your own photos with bundled wallpapers](doc/README.md#wallpapers). The entire library works offline. Reapply a picture or slideshow to fit a different screen, even without Wi-Fi.
- **Choose what you hear.** [Preview event sounds](doc/README.md#sounds), replace just one alert or choose a sign-in sound.
- **Keep a favorite combination.** [Customize](doc/README.md#customize) your desktop, then [save it in Library](doc/README.md#library-and-recovery) to use again.

## Terminal themes

Choose a palette, font and Bash or Zsh prompt. Terminal Undo is separate, so you can try a new prompt without losing a desktop change.

| Starship · Titus Rounded                                                        | Starship · Titus Sharp                                                        |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| ![Rounded prompt preview showing the home directory, then Git and Node.js details in a project](doc/image/README/terminal/titus-rounded.png) | ![Pointed prompt preview with the same project details and clock](doc/image/README/terminal/titus-sharp.png) |

[Set up your terminal](doc/README.md#terminal) · [Compare palettes](doc/GALLERY.md#terminal-palettes) · [Install fonts](doc/README.md#fonts)

## Install RTD Themes

**Already have RTD?** Press **Super** and search for **Theme Studio Plus!** first. If you find it, open it and [try your first change](doc/README.md#first-steps).

To install Studio on its own, allow about **4 GiB** for a typical install including staging, plus space for high-resolution output and upgrades. **Installing Studio does not change your current desktop.**

1. Open a terminal on your GNOME desktop.
2. Run the command below. It downloads the current installer from GitHub and runs it with Bash.
3. Review the administrator and package prompts. When installation finishes, open Studio as your normal user.

```bash
curl -fsSL https://raw.githubusercontent.com/vonschutter/RTD-Themes/main/plus-themes.sh | bash
```

[Review the installer first](doc/MAINTENANCE.md#install-time-preparation) · [Install with the full RTD suite](https://github.com/vonschutter/RTD-Setup#install)

## Getting started

1. Open **Theme Studio Plus!** from the app grid or run `rtd-theme-studio` as your normal user.
2. For a first change, open **Wallpapers**, search for **Yosemite** and click **Set Wallpaper** under one picture.
3. To put the previous background back, open **Library → Last Appearance Change → Undo** before applying anything else.

**Update:** Close Studio. For standalone installations, repeat the [install command](#install-rtd-themes). If RTD Setup manages this computer, run `rtd-self-update`. The first upgrade to the offline library downloads its master images. Later updates reuse matching files instead of fetching the whole collection again. Reopen Studio.

[Illustrated guide to all 11 pages](doc/README.md) · [Troubleshooting](doc/README.md#troubleshooting) · [KDE Plasma](doc/COMMANDS.md#kde-plasma)

## Engineering and architecture

[How Studio works](doc/MAINTENANCE.md) · [Command reference](doc/COMMANDS.md) · [Testing](doc/VALIDATION.md) · [Sources and licenses](doc/REFERENCES.md)

[Configuration files and command registration](doc/CONFIGURATION_FILES.md)
