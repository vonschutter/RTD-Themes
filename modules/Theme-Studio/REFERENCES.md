# Theme Studio research and implementation mapping

[Studio guide](README.md) · [Applied desktop gallery](../../doc/GALLERY.md) · [Validation](VALIDATION.md)

RTD Theme Studio is an independent implementation. The references below describe design influences, the community assets used by the app and the APIs it calls. They do not imply affiliation.

## OS Look, Plus! 98 and live extensions

- Windows styles use bundled [B00merang Windows 95](https://github.com/B00merang-Project/Windows-95), [Windows 10](https://github.com/B00merang-Project/Windows-10) and [Windows 10 Dark](https://github.com/B00merang-Project/Windows-10-Dark). The Classic dark palette is an RTD adaptation. Icon sources: [Chicago95](../../icon/README.md) and [We10X](https://github.com/yeyushengfan258/We10X-icon-theme).
- Mac uses the [WhiteSur GTK](https://github.com/vinceliuice/WhiteSur-gtk-theme) and [WhiteSur icon](https://github.com/vinceliuice/WhiteSur-icon-theme) revisions in the Studio catalog.
- [Dash to Panel](https://github.com/home-sweet-gnome/dash-to-panel) and [Dash to Dock](https://github.com/micheleg/dash-to-dock) provide the two layouts. Shell themes use [User Themes](https://extensions.gnome.org/extension/19/user-themes/).
- [Extension Manager's implementation](https://github.com/mjakeman/extension-manager/blob/a0b6d9b61958f2272e555cd8f95f57fea01427e9/src/local/exm-manager.c) uses the [Shell extensions D-Bus service](https://github.com/mjakeman/extension-manager/blob/a0b6d9b61958f2272e555cd8f95f57fea01427e9/src/local/org.gnome.Shell.Extensions.xml). The [Shell downloader](https://github.com/GNOME/gnome-shell/blob/gnome-50/js/ui/extensionDownloader.js) prompts, downloads, registers and enables a new extension. [ReloadExtension is deprecated](https://github.com/GNOME/gnome-shell/blob/gnome-50/js/ui/shellDBus.js). Copying files on disk alone does not register them with the current Shell.
- The [artwork notes](Media_files/plus98/ARTWORK.md) document the Plus! 98 reference material and generation prompts.

### Plus! 98 window colors

The 18 rows in [the palette table](presets.py) are RGB data from the `[Control Panel\Colors]` sections on the [Microsoft Plus! 98 retail disc](https://archive.org/details/PLUS98_201905), in `PLUS98/PLUS98.CAB`. See [Microsoft’s theme format](https://learn.microsoft.com/en-us/windows/win32/controls/themesfileformat-overview) and the [release announcement](https://news.microsoft.com/source/1998/06/25/microsoft-announces-immediate-availability-of-microsoft-plus-98/). No Windows software or theme files are installed.

In gallery order, the source filenames end in `.THE`: ARCHITEC, CATHY, CITYSCAP, CORBIS, DOONBURY, FALLINGL, FASHION, FOXTROT, GARFIELD, GEOMETRY, HORROR, JAZZ, PEANUTS, PHODISC, ROCKROLL, SCIFI, WIN98 and WOTRAVEL. The Garfield inactive title entry uses `255 208.128`; Studio interprets the dot as the missing space.

Each row contains seven background/foreground pairs: ActiveTitle/TitleText, InactiveTitle/InactiveTitleText, ButtonFace/ButtonText, Window/WindowText, Menu/MenuText, Hilight/HilightText and InfoWindow/InfoText. GTK uses the solid title color rather than reproducing Windows decorations or metrics. The renderer retains the supplied foreground when the pair has at least 4.5:1 contrast, otherwise it picks the more legible of black and white.

## Terminal sources

- [Starship integration](https://starship.rs/guide/) and [release binaries](https://github.com/starship/starship/releases/tag/v1.28.1). Starship reads Studio's own configuration via `STARSHIP_CONFIG`.
- [Titus Rounded](titus.toml) matches the [RTD Bash bundle](../../bash/starship-bash-theme.7z). Titus Sharp substitutes pointed end caps. GNOME Dark uses the dark colors of the GNOME palette shipped with Ptyxis.
- [Ptyxis palettes](https://gitlab.gnome.org/chergert/ptyxis/-/blob/main/README.md), GNOME Terminal and Tilix profile settings are written for the current desktop user only.
- [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts/tree/v3.5.1/patched-fonts) and [Microsoft Cascadia](https://github.com/microsoft/cascadia-code) via [Google Fonts](https://github.com/google/fonts/tree/main/ofl/cascadiacode). See the [pinned file catalog](terminal_fonts.json) for URLs and hashes. The optional [Microsoft Core Fonts installer](https://packages.debian.org/testing/fonts/ttf-mscorefonts-installer) is a distribution package, not part of RTD's font bundle.

## Product and application references

- [LinuxTex ThemeStudio on Payhip](https://payhip.com/LinuxTex): primary feature/design brief. Describes 30 looks, 15 GTK families, 17 icon families, 1,057 installable variants, original wallpapers, GTK4/Libadwaita GUI, terminal UI, component selection, local installation, removal, and Ubuntu reset. The listing does not publish the application source, paid asset collection, or full variant manifest.
- [hhanzla/Theme-Studio](https://github.com/hhanzla/Theme-Studio): an independently named GNOME customization manager whose README says development has stopped. Describes themes, cursors, extensions, app-grid organization and GDM styling. No evidence found linking it to LinuxTex. Its privileged GDM work is deliberately excluded from this user-local implementation.
- [GNOME Layout Manager](https://github.com/vmavromatis/gnome-layout-manager): an older preset/layout reference covering coordinated themes and extension dependencies. Its alpha status and old GNOME assumptions make its scripts unsuitable as a new backend.
- [Orchis](https://github.com/vinceliuice/Orchis-theme): documented theme/color/density options, optional GTK4 links, GTK rendering dependencies, and version-specific Shell styling.
- [Tela](https://github.com/vinceliuice/Tela-icon-theme): documented user-local installation destination and selectable folder-color variants.
- [WhiteSur](https://github.com/vinceliuice/WhiteSur-gtk-theme), [Colloid](https://github.com/vinceliuice/Colloid-gtk-theme), [Graphite](https://github.com/vinceliuice/Graphite-gtk-theme), [Fluent](https://github.com/vinceliuice/Fluent-gtk-theme), and [Qogir](https://github.com/vinceliuice/Qogir-theme): profile options are based on upstream documentation, not a generic unvalidated shell argument field.
- [Everforest](https://github.com/Fausto-Korpsvart/Everforest-GTK-Theme), [Gruvbox](https://github.com/Fausto-Korpsvart/Gruvbox-GTK-Theme), [Rose Pine](https://github.com/Fausto-Korpsvart/Rose-Pine-GTK-Theme), and [Tokyo Night](https://github.com/Fausto-Korpsvart/Tokyonight-GTK-Theme): source compilation, GTK4 assets, and appearance/size/accent controls.

## Feature mapping

| Reference capability | RTD implementation |
| --- | --- |
| Coordinated looks | 30 independently composed presets; automatic installation of missing community families |
| Original high-resolution wallpapers | 30 deterministic original vector compositions, 3840×2160, generated locally |
| Theme/icon catalog | 16 GTK and 17 icon families with immutable source commits in [catalog.json](catalog.json) |
| OS Look | Six light and dark presets with GNOME Shell layouts, window controls and reversible dock or panel settings |
| Plus! | 18 separate wallpaper and accent palettes, matching folder and desktop icons, and available cursors |
| Terminal | Seven editable palettes, native profile or portable shell colors, Starship and built-in prompts, independent Undo |
| Fonts | Ten local Nerd Font Mono families, checked online downloads and optional distribution-managed Microsoft Core Fonts |
| Build profiles | Family-specific options and installed variants detected from disk |
| Light/dark, colors, compact, solid, scaling | Installed variants plus allowlisted upstream build profiles; WhiteSur high-definition assets and scalable icon families |
| Shell themes | Installed Shell discovery and explicit User Themes extension checks |
| GTK4/Libadwaita | Automatic CSS imports when available with original-file preservation, transactional rollback and reset |
| Visual discovery | Wallpaper/palette cards, family search, upstream preview links, installed-variant selectors |
| Local and reversible | User directories only, isolated source builds, settings preflight, snapshot/undo/recovery |
| Removal | Managed-family ownership manifest and active-use protection |
| Ubuntu reset | Yaru selection and default appearance keys, without resetting unrelated GNOME state |
| Graphical and terminal access | GTK4/Libadwaita GUI, interactive terminal menu, scriptable CLI using one backend |
| App-grid entry | Per-user desktop file, no system installation |
| Licenses and sources | Repository/revision/digest in manifest; upstream README/license/notice files retained locally |

## Asset provenance and source adaptations

The [source mirror](../../archive/README.md) packages the catalog’s pinned GitHub sources for offline use. Studio checks the manifest revision and SHA-256 before extracting a mirrored source. Installed copies retain available upstream notices. Checksums verify local integrity; they are not upstream signatures.

The built-in wallpaper generator and UI are original repository code. No paid LinuxTex assets or third-party application source were copied.

Fausto-Korpsvart repositories build from their `themes` directory; unrelated bundled icon trees are omitted during GTK-source extraction. BeautyLine's pinned archive contains absolute links to its author's `/home/kde` directory. An explicit catalog mapping rewrites only that known prefix to the corresponding files inside the downloaded BeautyLine tree. Unknown external symlinks remain rejected. Dangling upstream links are omitted rather than copied as broken user assets.

The OS Look cards illustrate layout, while Looks and Plus! show wallpaper previews. The [desktop gallery](../../doc/GALLERY.md) shows actual GNOME captures. Theme artwork and Shell/Libadwaita behavior vary across GNOME and application versions. Native GNOME accent changes do not recolor every third-party GTK stylesheet; select an appropriate installed color variant when needed.
