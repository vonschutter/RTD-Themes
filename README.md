# Theme Studio Plus! for GNOME

Give GNOME a familiar taskbar, switch to a Mac-style dock, or keep your layout and change just the colors. **Theme Studio Plus!** lets you preview a style, choose what changes and undo the last change from one window.

[Install RTD Themes](#install-rtd-themes) · [Step-by-step guide](modules/Theme-Studio/README.md) · [Screenshot gallery](doc/GALLERY.md) · [Update](#getting-started)

[![Falling Leaves applied to Mac Dark: Files has orange folders on the left, while Studio shows the selected Icons, Window tint and Wallpaper options on the right.](doc/image/guide/falling-leaves-desktop.png)](doc/image/guide/falling-leaves-desktop.png)

*Falling Leaves on Mac Dark: the dock and window controls stay put while the wallpaper, window tint and folders change. [Try Falling Leaves](modules/Theme-Studio/README.md#falling-leaves) or [compare the desktop before and after](doc/GALLERY.md#keep-the-layout-change-the-colors).*

## What would you like to change?

| [Windows 95 Classic · Light](modules/Theme-Studio/README.md#os-look-and-plus) | [Mac · Dark](modules/Theme-Studio/README.md#os-look-and-plus) |
| --- | --- |
| [![Square window controls, Chicago95 folders and a silver taskbar with the categorized Apps menu open](modules/Theme-Studio/Media_files/classic-menu.png)](modules/Theme-Studio/Media_files/classic-menu.png) | [![Blue folders in Files, three window buttons on the left and a centered dock over the Mojave night wallpaper](modules/Theme-Studio/Media_files/os-previews/mac-dark.png)](modules/Theme-Studio/Media_files/os-previews/mac-dark.png) |

- **Start with a complete desktop.** Pick one of [30 coordinated Looks](modules/Theme-Studio/README.md#looks), or choose Windows 95 Classic, Windows 10 or Mac in [light or dark mode](doc/GALLERY.md#os-look).
- **Keep your layout.** Use [Plus!](modules/Theme-Studio/README.md#plus-palettes) to pick individual parts of 19 palettes. Change [widgets, the GNOME panel or icons](modules/Theme-Studio/README.md#widget-themes-gnome-shell-themes-and-icons) independently.
- **Rotate your backgrounds.** [Combine your own photos with bundled wallpapers](modules/Theme-Studio/README.md#wallpapers). The slideshow keeps running after you close Studio.
- **Choose what you hear.** [Preview event sounds](modules/Theme-Studio/README.md#sounds), replace just one alert or choose a sign-in sound.
- **Keep a favorite combination.** [Customize](modules/Theme-Studio/README.md#customize) your desktop, then [save it in Library](modules/Theme-Studio/README.md#library-and-recovery) to use again.

## Terminal themes

Choose a palette, font and Bash or Zsh prompt. Terminal Undo is separate, so you can try a new prompt without losing a desktop change.

| Starship · Titus Rounded                                                        | Starship · Titus Sharp                                                        |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| ![Rounded prompt preview showing the home directory, then Git and Node.js details in a project](doc/image/README/terminal/titus-rounded.png) | ![Pointed prompt preview with the same project details and clock](doc/image/README/terminal/titus-sharp.png) |

[Set up your terminal](modules/Theme-Studio/README.md#terminal) · [Compare palettes](doc/GALLERY.md#terminal-palettes) · [Install fonts](modules/Theme-Studio/README.md#fonts)

## Install RTD Themes

**Already have RTD?** Press **Super** and search for **Theme Studio Plus!** first. If you find it, open it and [try your first change](modules/Theme-Studio/README.md#first-steps).

To install Studio on its own, allow about **4 GiB** plus temporary space. **Installing Studio does not change your current desktop.**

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

**Update:** Close Studio. For standalone installations, repeat the [install command](#install-rtd-themes). If RTD Setup manages this computer, run `rtd-self-update`. Reopen Studio.

[Illustrated guide to all 11 pages](modules/Theme-Studio/README.md) · [Troubleshooting](modules/Theme-Studio/README.md#troubleshooting) · [KDE Plasma](doc/COMMANDS.md#kde-plasma)

## Engineering and architecture

[How Studio works](doc/MAINTENANCE.md) · [Command reference](doc/COMMANDS.md) · [Testing](modules/Theme-Studio/VALIDATION.md) · [Sources and licenses](modules/Theme-Studio/REFERENCES.md)
