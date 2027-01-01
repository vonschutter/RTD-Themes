# RTD Themes

Use **Theme Studio Plus!** to give GNOME a familiar layout, change the colors and wallpaper, or set up your terminal.

[Install RTD Themes](#install-rtd-themes) · [Theme Studio Plus! guide](modules/Theme-Studio/README.md) · [Screenshot gallery](doc/GALLERY.md) · [Terminal themes](#terminal-themes) · [Full RTD Setup](https://github.com/vonschutter/RTD-Setup#install)

![Falling Leaves on the Mac Dark desktop with matching folders](doc/image/README/falling-leaves.jpg)

*Falling Leaves is one of 19 Plus! palettes. [See it applied to Mac Dark](doc/GALLERY.md#keep-the-layout-change-the-colors) or [browse all 19 wallpapers](doc/GALLERY.md#plus-98-palettes).*

## Install RTD Themes

To install **just RTD Themes** on Linux, run this in a terminal. It runs code from this repository’s `main` branch and requests administrator access for a system-wide install. You don’t need the other RTD tools.

```bash
curl -fsSL https://raw.githubusercontent.com/vonschutter/RTD-Themes/main/plus-themes.sh | bash
```

To review the script first, download it into an empty directory and run it with `--install`:

```bash
curl -fsSLo plus-themes.sh https://raw.githubusercontent.com/vonschutter/RTD-Themes/main/plus-themes.sh
less plus-themes.sh
bash plus-themes.sh --install
```

The [bootstrap](plus-themes.sh) checks Git and Python 3.10+, then stages `main` for `/opt/rtd/themes`. The [installer](modules/installer/install.py) checks GTK 4 and Libadwaita and tries available archive readers before requesting another one. It now prepares build and font tools and, on GNOME, installs compatible **User Themes**, **Dash to Panel** and **Dash to Dock** extensions without activating them. Review the terminal prompt before adding system packages or GNOME Extensions downloads. [Check requirements or retry](modules/Theme-Studio/README.md#install-time-preparation). Allow up to **4 GiB** for standalone Themes, plus staging space and any previous installation. A fresh install fetches just one wallpaper size. Updates reuse the installed pictures when their names and contents match that size. A full development clone downloads every size.

- **Menu:** Search for **Theme Studio Plus!** to open Theme Studio Plus!, or run `rtd-theme-studio` without sudo.
- **Icons:** All seven [bundled icon packs](doc/ICONS.md) provide 40 variants. Open **Icons** and select **Apply** on an installed variant.
- **Wallpapers:** Open [Wallpapers](modules/Theme-Studio/README.md#wallpapers) to search 846 pictures across 11 new categories, the original 87 RTD backgrounds and the Plus! palettes. Set one picture or start a native GNOME slideshow.

Installation leaves your current wallpaper, icons, layout and shell settings unchanged.

## Getting started

Full RTD desktop and VDI installations already include **RTD → Theme Studio Plus!**. With an existing managed installation, `--install` asks the installed Setup to update the selected components, adding Themes if necessary. It does not create a second checkout or independently overwrite managed registrations.

| Open | Installed command | From this checkout |
| --- | --- | --- |
| Theme Studio Plus! on GNOME | `rtd-theme-studio` | `./plus-themes.sh --studio` |
| Studio’s interactive text menu | `rtd-theme-studio --terminal` | `./plus-themes.sh --studio --terminal` |

**Updating:** Close Studio. For a standalone installation, rerun the [install command](#install-rtd-themes). It fetches the latest `main` and stops if the checkout has local changes. For full RTD, use `rtd-self-update`. If an older updater only downloaded the installer, follow the [upgrade instructions](https://github.com/vonschutter/RTD-Setup#upgrading-an-existing-installation).

## Theme Studio Plus! on GNOME

Start with **Looks** for one of 30 coordinated desktops, or **OS Look** for Windows 95 Classic, Windows 10 or Mac in light or dark mode.

| [OS Look](modules/Theme-Studio/README.md#os-look-and-plus) | [Plus!](modules/Theme-Studio/README.md#plus-palettes) |
| --- | --- |
| [![All six OS layout choices in Theme Studio Plus!](modules/Theme-Studio/Media_files/os-look.png)](modules/Theme-Studio/Media_files/os-look.png) | [![Plus! 98 wallpaper cards with matching accent colors](modules/Theme-Studio/Media_files/plus-gallery.png)](modules/Theme-Studio/Media_files/plus-gallery.png) |
| Changes the taskbar or dock, window controls, application style, icons and wallpaper. | Pick from 19 palettes. Change highlights, icons, wallpaper and an available pointer without moving the panel or window buttons. |

**Sound themes** pair 18 collections of classic effects with all 19 Plus! palettes and six OS looks. Preview each card’s login sound, choose another set, or uncheck **Sound theme** to keep your current audio. [Browse pairings and edit individual events](modules/Theme-Studio/README.md#sounds). Setup extracts the 296 clips once; applying a look does not require another download.

### Try Falling Leaves on Mac Dark

1. In **OS Look**, select **Apply OS Look** on **Mac · Dark**. Skip this step to keep your current layout.
2. In **Plus!**, select **Apply Plus! theme** on **Falling Leaves**.
3. In **Terminal**, choose **Violet** and **Starship · Compact**, then select **Apply terminal theme**. Open a new terminal window.

![Falling Leaves applied to GNOME with orange folders, a Mac-style dock and the Violet terminal palette](doc/image/README/falling-leaves.jpg)

To go back from Falling Leaves to Mac Dark, click **Undo last change**. The terminal has its own Undo. Switching full looks restores the layout settings the previous look changed. RTD keeps the categorized GNOME overview and your personal folders.

Use [Widget Themes, GNOME Shell Themes and Icons](modules/Theme-Studio/README.md#widget-themes-gnome-shell-themes-and-icons) to change applications, the panel and menus, or icons independently. Each page opens on installed styles. Use **Add or Remove** for the family catalog, **Customize** to mix components and **Library** to save or restore a look. The [local source archive](doc/SOURCES.md) covers all 16 GTK and 16 buildable icon families. Missing system tools, Shell extensions and optional online fonts may still need Internet access.

## Wallpapers

![Wallpaper collections with rotation controls](modules/Theme-Studio/Media_files/wallpapers.png)

Choose **Browse** to find one image or **Start Slideshow** to rotate a category. Use **Get More Wallpapers** to add files or a folder from Pictures. Tick pictures in any collection and open **My Selection** to combine them. Studio can close after you apply the slideshow.

```bash
rtd-theme-studio list wallpapers --search yosemite
rtd-theme-studio slideshow --category Nature --minutes 30 --fade 5 --shuffle
```

See [wallpaper storage and display matching](modules/Theme-Studio/README.md#wallpapers) for the resolution override and installation details.

## Terminal themes

The Chris Titus-inspired Starship prompts show your username, directory and local time. [See how the prompt changes in a Git project](doc/GALLERY.md#titus-prompts) as you stage a file.

| Starship · Titus Rounded | Starship · Titus Sharp |
| --- | --- |
| ![Studio preview with rounded ends](doc/image/README/terminal/titus-rounded.png) | ![Studio preview with pointed ends](doc/image/README/terminal/titus-sharp.png) |

1. In [**Theme Studio Plus! → Terminal**](modules/Theme-Studio/README.md#terminal), select your terminal and the shell you use (**Bash** or **Zsh**).
2. Under **Prompt**, choose **Starship · Titus Rounded** or **Starship · Titus Sharp**. For the look above, keep **GNOME Dark** and **DroidSansM Nerd Font** at **10 pt**.
3. Click **Apply terminal theme**, review any installation prompts, then open a **new terminal window**. To go back, select **Undo terminal change** and open another window.

Studio supports Ptyxis, GNOME Terminal and Tilix. For other compatible terminals, use portable shell colors and set the font in the terminal itself. You can also [keep your current colors and font](modules/Theme-Studio/README.md#titus-prompts), [choose another palette](doc/GALLERY.md#terminal-palettes) or [install fonts](modules/Theme-Studio/README.md#fonts) without changing the prompt.

> **Two different terminal commands:** `rtd-theme-studio --terminal` opens Studio’s text menu. The top-level `./plus-themes.sh --terminal` installs **shared** Nerd Fonts and Starship. When started as your desktop user, it then applies a reversible Titus Rounded Bash prompt for your account. Running it as root installs only the shared assets.

## KDE Plasma

From a checkout, run `./plus-themes.sh --install-plasma`. Choose RTD Crisp, RTD Windows 11 Light or Dark, or WhiteSur in **System Settings → Global Theme**. The GNOME controls do not configure Plasma.

## Installation architecture

```mermaid
flowchart TD
    Solo["Standalone bootstrap: fetch main"] --> Prepare["Themes installer: one preparation path"]
    Managed["Core: verified checkout and modules/installer/install.json"] --> Prepare
    Prepare --> Dependencies["Live only: check and resolve requirements"]
    Prepare -->|Test root| Assets["Verify archives and build icons"]
    Dependencies --> Assets
    Assets --> Plan["Launcher, wallpaper XML, links and asset receipt"]
    Plan -->|Standalone| Own["Themes publishes with failure recovery"]
    Plan -->|Managed| Core["Core journals, activates and verifies the plan"]
```

[install.json](modules/installer/install.json) declares the managed layout and required files. Both modes use [install.py](modules/installer/install.py) and the [same launcher definition](modules/Theme-Studio/tools.json). Both install Studio in `/opt/rtd/themes/modules/Theme-Studio/`. The menu entry and `/usr/local/bin/rtd-theme-studio` point there. Neither installation applies personal settings. Managed updates and rollback belong to [RTD Setup](https://github.com/vonschutter/RTD-Setup/blob/main/docs/ARCHITECTURE.md).

All installable collections live in [payload](payload/), grouped by category. The installer expands the original wallpapers, Plus! artwork and sound clips at their existing paths. Shared icon variants, Plus! sounds and the selected display collection live in `assets/icons/`, `assets/sounds/` and `assets/wallpapers/` under `/opt/rtd/themes`. See [payload layout and update checks](doc/MAINTENANCE.md).

## Installation and recovery

- **Wallpaper download errors:** Run `rtd-self-update` again for a managed installation, or rerun the standalone bootstrap above. No GitHub username is needed for public packs. If a new pack is required, check access to `raw.githubusercontent.com` and `github.com`. An interrupted or unverified download is never published.
- **Upgrading from the split layout:** Use your usual update command. It moves Studio and the generated assets together and updates the system links. You do not need to move or delete anything by hand. At GNOME login, Studio updates unedited RTD personal launchers and login-sound entries that still point to the old location.

- The standalone installer stages and verifies the checkout and icon packs before replacing an installation. If registration fails, it restores the previous files. The receipt at `/opt/rtd/themes/assets/receipt.json` records the downloaded commit, icon variants, sounds and wallpapers. The installer checks generated assets separately from Git before updating. If the installer reports a conflict, back up your changes before moving the conflicting files and retrying.
- Themes are applied to the current account. Review any package or extension prompt. Restart open apps after changing GTK styles. A newly installed or updated extension may occasionally require signing out and back in.
- Use [Library & Recovery](modules/Theme-Studio/README.md#library-and-recovery) for desktop changes. Use **Undo terminal change** on the Terminal tab for shell and terminal changes.
- The [legacy installer](plus-themes.sh) also provides administrator options such as `--all`, `--gtk`, `--kde`, `--icons`, `--fonts`, `--wallpaper` and `--bash`. These use verified assets, not vendor setup scripts. Automatic preparation does not select a wallpaper or change a shell prompt. They are not required to use the galleries.

## Development

See [validation and test commands](modules/Theme-Studio/VALIDATION.md), [theme sources and licenses](modules/Theme-Studio/REFERENCES.md), the [archive maintenance guide](doc/SOURCES.md) and the [local pack catalog](modules/Theme-Studio/packs.json).
