# RTD Themes

**[Theme Manager](modules/theme-manager/README.md)** is the place to apply the local RTD collection and save your own combinations. **[Theme Studio](modules/Theme-Studio/README.md)** is a separate app for discovering, downloading and mixing community themes. Both ship with the [RTD desktop and VDI installer](https://github.com/vonschutter/RTD-Setup). Open either from the applications menu or a terminal, without sudo.

![Plus! theme gallery](modules/theme-manager/Media_files/main-window.png)

## Theme Studio on GNOME

Launch **RTD Theme Studio** or run `./plus-themes.sh --studio`. Choose **OS Look** for Windows 95 Classic, Windows 10 or Mac in light or dark mode. Choose **Plus!** for 18 [Plus! 98-inspired palettes](modules/Theme-Studio/README.md#os-look-and-plus) that change the wallpaper, highlights, icons and available pointer without rearranging the desktop. Apply an OS look first, then a palette. Both use Studio’s **Undo last change**.

Switching full looks restores the previous layout preferences before applying the next look. Only Mac places the controls on the left. Classic themes use compact title bars. Plus! palettes and individual selections leave the layout alone. RTD keeps the categorized GNOME app overview and personal folders.

All 33 community theme and icon sources are [archived locally](archive/README.md). Installing a new family does not require GitHub when the archive matches. Missing build tools or GNOME extensions can still need a connection.

## Theme Manager

On GNOME, open **Plus! Themes**, select a wallpaper preview, check the parts you want and click **Apply selected parts**. Use **Individual Elements → Save as Plus! theme** to keep a personal combination, or **Undo last theme** to restore the previous Plus! settings. Applications include GTK 3 and available GTK 4 styles, including client-drawn window borders. Restart open apps after applying. Classic 95 includes [Chicago95 icons](icon/README.md). **Shell** and **Layout** install missing GNOME extensions for your account; leave both unchecked for an offline change without extension setup.

From a checkout, the same choices are available without a system-wide theme install:

```bash
./plus-themes.sh --manager
./plus-themes.sh --list-packs
./plus-themes.sh --apply-pack classic-95 --only gtk wallpaper
./plus-themes.sh --undo-pack
./plus-themes.sh --studio
```

Plasma users can add RTD Crisp and the two RTD Windows 11 variants with `./plus-themes.sh --install-plasma`, then choose a theme in **System Settings → Global Theme**. The GNOME controls do not write Plasma settings.

The [pack catalog](packs.json) references the existing archives and wallpapers. RTD tries bsdtar, GnomeAutoar and available 7-Zip readers to unpack verified local assets under the current account. If none can handle the selected pack, RTD offers to install a reader and automatically retries your selection. They do not execute archive installers. The legacy administrator options in [plus-themes.sh](plus-themes.sh), including `--all`, are for machine-wide provisioning and can run package installers. The [look-switcher command](modules/rtd-desktop-look-switcher.mod/README.md) remains an alias.

## Terminal themes

Open **Theme Studio → [Terminal](modules/Theme-Studio/README.md#terminal)** for a live preview, editable colors, Bash and Zsh prompts, user-local Nerd Fonts and optional Microsoft fonts. Use **Undo terminal change** to restore the previous prompt and palette independently of your desktop look.

**Legacy administrator command:** `./plus-themes.sh --terminal` (also `--term` or `--bash`) installs the bundled Nerd Fonts system-wide, refreshes Fontconfig and verifies SauceCodePro before running the Starship setup. This administrator operation also changes Bash startup files. Use `./plus-themes.sh --fonts` for fonts alone. Both require 7-Zip and Fontconfig.

## Development

Keep Core and Desktop as sibling checkouts for dependency and extension integration. Run these checks from the Themes checkout:

```bash
RTD_TEST_ARCHIVES=1 python3 -B -m unittest discover -s modules/theme-manager/tests
python3 -B -m unittest discover -s modules/Theme-Studio/tests
python3 ../RTD-Core-Admin-Tools/core/sync-module-bootstraps.py --check --modules modules
```

## Samples of themes:

---

| ![Plus Themes](image/README/ScrKDE-Win11.png "Windows Light") | ![Plus Themes](image/README/ScrWinDk.jpg "Windows Dark") |
| -------------------------------------------------------- | --------------------------------------------------- |
| ![Plus Themes](image/README/ScrKDE-Crisp.jpg "KDE Crisp")     | ![Plus Themes](image/README/ScrMacDk.jpg "Mac Dark")     |

---

