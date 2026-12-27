# RTD Themes

Use **RTD Theme Studio** to give GNOME a familiar layout, change the colors and wallpaper, or set up your terminal.

[Theme Studio guide](modules/Theme-Studio/README.md) · [Screenshot gallery](GALLERY.md) · [Install RTD](https://github.com/vonschutter/RTD-Setup#install)

![Falling Leaves wallpaper with orange and red maple leaves on a dark forest floor](modules/Theme-Studio/Media_files/plus98/falling-leaves.jpg)

*Falling Leaves is one of 18 Plus! palettes. [See it applied to Mac Dark](GALLERY.md#keep-the-layout-change-the-colors) or [browse all 18 wallpapers](GALLERY.md#plus-98-palettes).*

## Getting started

RTD desktop and VDI installations include Theme Studio. Open **RTD → RTD Theme Studio** in the applications menu, or run one of these commands **as your desktop user, without sudo**.

| Open | Installed command | From this checkout |
| --- | --- | --- |
| Theme Studio on GNOME | `rtd-theme-studio` | `./plus-themes.sh --studio` |
| Studio’s interactive text menu | `rtd-theme-studio --terminal` | `./plus-themes.sh --studio --terminal` |

If you already have RTD but don’t see **OS Look**, **Plus!** and **Terminal**, close Studio, run `rtd-self-update`, then reopen it. The updater uses the Themes revision selected by RTD Setup. If an older updater only downloaded the installer, follow the [upgrade instructions](https://github.com/vonschutter/RTD-Setup#upgrading-an-existing-installation).

## Theme Studio on GNOME

Start with **Looks** for one of 30 coordinated desktops, or **OS Look** for Windows 95 Classic, Windows 10 or Mac in light or dark mode.

| [OS Look](modules/Theme-Studio/README.md#os-look-and-plus) | [Plus!](modules/Theme-Studio/README.md#plus-palettes) |
| --- | --- |
| [![All six OS layout choices in Theme Studio](modules/Theme-Studio/Media_files/os-look.png)](modules/Theme-Studio/Media_files/os-look.png) | [![Plus! 98 wallpaper cards with matching accent colors](modules/Theme-Studio/Media_files/plus-gallery.png)](modules/Theme-Studio/Media_files/plus-gallery.png) |
| Changes the taskbar or dock, window controls, application style, icons and wallpaper. | Pick from 18 palettes. Change highlights, icons, wallpaper and an available pointer without moving the panel or window buttons. |

### Try Falling Leaves on Mac Dark

1. In **OS Look**, select **Apply OS Look** on **Mac · Dark**. Skip this step to keep your current layout.
2. In **Plus!**, select **Apply Plus! theme** on **Falling Leaves**.
3. In **Terminal**, choose **Violet** and **Starship · Compact**, then select **Apply terminal theme**. Open a new terminal window.

![Falling Leaves applied to GNOME with orange folders, a Mac-style dock and the Violet terminal palette](image/README/falling-leaves.jpg)

To go back from Falling Leaves to Mac Dark, click **Undo last change**. The terminal has its own Undo. Switching full looks restores the layout settings the previous look changed. RTD keeps the categorized GNOME overview and your personal folders.

Use **Themes** and **Icons** to install individual families, **Customize** to mix them and **Library & Recovery** to save or restore a look. The [local source archive](archive/README.md) covers all 16 GTK and 17 icon families. Missing system tools, Shell extensions and optional online fonts may still need Internet access.

## Terminal themes

[![Terminal tab showing the Starship Titus Rounded preview, editable ANSI colors and bundled font installer](modules/Theme-Studio/Media_files/terminal.png)](modules/Theme-Studio/README.md#terminal)

For a segmented prompt, choose [Starship · Titus Rounded or Titus Sharp](GALLERY.md#titus-prompts). Both show your current directory and time, plus Git status and language versions when relevant. Studio selects GNOME Dark and DroidSansM Nerd Font at 10 pt to match the preview.

You can also choose a [terminal palette, prompt and font](modules/Theme-Studio/README.md#terminal) independently. Studio supports Ptyxis, GNOME Terminal and Tilix, with portable shell colors for other compatible terminals. Install one or all ten bundled Nerd Font Mono families, or choose online Nerd Fonts or Microsoft fonts.

> **Two different terminal commands:** `rtd-theme-studio --terminal` opens Studio’s text menu. The top-level `./plus-themes.sh --terminal` is a legacy **system-wide** Nerd Fonts and Starship installer that changes Bash startup files. Use the Studio tab for per-user changes.

## KDE Plasma

From a checkout, run `./plus-themes.sh --install-plasma`. Choose RTD Crisp, RTD Windows 11 Light or RTD Windows 11 Dark in **System Settings → Global Theme**. The GNOME controls do not configure Plasma.

## Installation and recovery

- Themes are applied to the current account. Review any package or extension prompt. Restart open apps after changing GTK styles. A newly installed or updated extension may occasionally require signing out and back in.
- Use [Library & Recovery](modules/Theme-Studio/README.md#library-and-recovery) for desktop changes. Use **Undo terminal change** on the Terminal tab for shell and terminal changes.
- The [legacy installer](plus-themes.sh) also provides administrator options such as `--all`, `--gtk`, `--kde`, `--icons`, `--fonts`, `--wallpaper` and `--bash`. These can install software and run archive scripts. They are not required to use the galleries.

## Development

See [validation and test commands](modules/Theme-Studio/VALIDATION.md), [theme sources and licenses](modules/Theme-Studio/REFERENCES.md), the [archive maintenance guide](archive/README.md) and the [local pack catalog](packs.json).
