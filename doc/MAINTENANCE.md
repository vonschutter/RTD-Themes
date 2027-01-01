# Engineering and architecture

[Start here](../README.md) · [Illustrated user guide](README.md) · [Command reference](COMMANDS.md) · [Validation](VALIDATION.md)

**Theme Studio Plus!** separates preparing shared assets from changing one account’s appearance. The installer does not select a look. The graphical app, text menu and command line use the same user-level engine.

[Installation](#installation-architecture) · [Runtime](#applying-a-change) · [Code map](#ownership) · [Payload](#payload-contract) · [Updates](#update-and-rollback) · [Files](#files-and-recovery) · [Diagnostics](#diagnostics)

## Installation architecture

```mermaid
flowchart TD
    Solo["Standalone bootstrap"] --> Checkout["Themes checkout from main"]
    Setup["RTD Setup: selected components"] --> Checkout
    Checkout --> Prepare["Shared Themes installer: preflight and private staging"]
    Prepare --> Assets["Verify archives, expand media and prepare icons"]
    Assets --> Plan["Launcher, wallpaper XML, links and asset receipt"]
    Plan -->|Standalone| Own["Themes publishes or restores the previous files"]
    Plan -->|Managed| Core["Core journals, activates and verifies the plan"]
```

| | Standalone | Managed by RTD Setup |
| --- | --- | --- |
| Entry point | [Standalone bootstrap](../plus-themes.sh) | [RTD Setup](https://github.com/vonschutter/RTD-Setup) with Themes selected |
| Publication | Themes replaces its own staged Git checkout and registers links | Setup fetches the sources; Core publishes the plan under the component prefix, without a nested checkout |
| Update | Repeat the [installation command](../README.md#install-rtd-themes) | Run `rtd-self-update`; `rtd-self-update --rollback` restores the previous **RTD installation**, not a user look |
| Integrity | Git checks plus hashes for generated assets and individually expanded media | Core’s managed file and tree hashes, registration receipt and rollback journal |

Both use [install.py](../modules/installer/install.py), [install.json for the managed layout](../modules/installer/install.json) and the [same launcher definition](../modules/Theme-Studio/tools.json). The application lives in `/opt/rtd/themes/modules/Theme-Studio/`. Both the menu entry and `/usr/local/bin/rtd-theme-studio` target that module. When the Themes bootstrap detects a managed installation, it fetches RTD Setup from `main`, preserves the saved selection and adds Themes if absent. Both paths use the same incremental checkout and offline rendering code.

### Install-time preparation

The standalone bootstrap checks Git and Python 3.10+. Both live installation paths use [install support](../modules/Theme-Studio/install_support.py) to check GTK 4, Libadwaita, PyGObject, Fontconfig, Pillow with JPEG and PNG support, build tools and appropriate GNOME packages. An existing reader is tried before requesting another one. The standalone path asks before provisioning; the managed path uses Setup’s selection. A redirected `--root` stages files without provisioning the host.

On GNOME, installation checks User Themes, Dash to Panel, Dash to Dock and Apps Menu for compatible Shell versions and settings schemas. Distribution packages are preferred; compatible fallback bundles go under `/usr/local/share/gnome-shell/extensions`. This does not activate a new layout. When a preset is applied, Studio checks its exact requirements again, including Apps Menu on Windows layouts. It can offer a per-user installation if needed.

To inspect the bootstrap before running it, download into an empty directory:

```bash
curl -fsSLo plus-themes.sh https://raw.githubusercontent.com/vonschutter/RTD-Themes/main/plus-themes.sh
less plus-themes.sh
bash plus-themes.sh --install
```

The optional shared-asset switches `--gtk`, `--kde`, `--icons`, `--fonts`, `--wallpaper` and `--all` are administrator operations, not gallery buttons. `--all` includes the shared terminal assets. See the [terminal distinction](COMMANDS.md) before using `--terminal` or its aliases. Automatic desktop preparation never applies a personal Bash prompt.

## Applying a change

1. **Resolve prerequisites.** The [launcher](../modules/Theme-Studio/rtd-theme-studio) checks the runtime. [Requirement handling](../modules/Theme-Studio/theme_requirements.py) and [extension handling](../modules/Theme-Studio/gnome_extensions.py) reuse installed tools, ask before interactive repairs, verify the result and continue with the original choice. Run Studio as the desktop user.
2. **Prepare the assets.** A family is a source collection. A variant is an installed directory or Shell stylesheet. Selecting a variant does not select a same-named counterpart. Studio verifies shipped [sources](SOURCES.md) before extraction. Builds that require an upstream installer run as the user inside Bubblewrap, without network, session bus or access to the real home. Missing build dependencies and user-namespace restrictions can still block a build.
3. **Plan one transaction.** A full Look, OS Look or saved combination sets aside prior GTK 3 and 4 overrides and filters appearance keys from `settings.ini`. It preserves unrelated preferences, bookmarks and the targets of linked stylesheets. Studio calculates the changes to the dock, panel and extension lists against the original baseline. Partial operations such as a single wallpaper or a Plus! tint do not perform a full reset.
4. **Snapshot, apply and verify.** Studio checks writable settings, snapshots affected values and files, and records the pending operation. An error during application triggers rollback. On success the last-change pointer identifies the snapshot for Undo. Asset installation and package provisioning are not reverted by appearance Undo. GNOME overview categorization is independent of the snapshot.
5. **Refresh applications.** GTK can retain its startup stylesheet. The optional [Files extension](../modules/Theme-Studio/rtd_live_files.py) monitors Studio’s transaction markers, not documents. It swaps its own provider only after the pending marker disappears. Other applications may need a restart. Sandboxed applications keep their existing permissions.

### Rendering and previews

- **Community Looks** use a generated 3840 × 2160 SVG wallpaper, a GTK family, a translucent wash and matching folder artwork that inherits application icons from the chosen family. The Files card is an illustration, not a screen capture.
- **OS Look** uses [desktop captures](GALLERY.md#os-look) for its cards. Windows layouts generate user-local Shell styles for the panel and Apps menu; GTK 4 rules target the relevant widgets rather than importing a legacy theme wholesale. Mac uses WhiteSur and Dash to Dock. [Layout tracking](../modules/Theme-Studio/desktop.py) restores only preferences still owned by Studio. A later Shell selection can release Studio’s inline panel colors without moving the taskbar.
- **Plus!** uses independent component choices and [reference images](GALLERY.md#plus-98-palettes). The marked GTK wash is replaceable; [palette notes](REFERENCES.md#plus-98-window-colors) explain the tint strengths. Shell tint is separate. A full-size preview is never written onto the wallpaper.
- **Widget Themes** can import available GTK 4 CSS explicitly. **GNOME Shell Themes** samples literal colors, margins and corners from the selected stylesheet without loading Shell CSS into the app. A theme can use variables, transparency or extension styling that the sample cannot reproduce. **Icons** samples representative files, with fallback icons where needed.
- **Wallpapers** use GNOME’s light and dark picture URIs. The [wallpaper engine](../modules/Theme-Studio/wallpapers.py) writes content-addressed slideshow XML referencing stable local images. No timer service is installed. GNOME’s system catalog includes separate 15-minute category loops. The Studio interval controls its own playlist.
- **Sounds** use a complete, per-user freedesktop event map, not an overlay on the previous directory. Studio copies selected clips, shares identical samples where possible and records the login action with desktop Undo. A recognized previous RTD startup action is suspended to prevent double playback. Applications decide which events to emit.
- **Terminal** uses a separate journal, marked Bash or Zsh startup sections and its own Starship configuration. Native terminal profiles and portable OSC colors follow different paths. The selected shell’s other interactive sessions can see the same prompt. Studio does not replace an existing personal Starship file.

## Ownership

| Operation | Where to change it |
| --- | --- |
| Bootstrap, pipe input, administrator switches | [plus-themes.sh](../plus-themes.sh) dispatches to Studio or the installer. Only bootstrap code should run before a checkout exists. |
| Prepare shared resources and registrations | [Installer](../modules/installer/install.py) and [component description](../modules/installer/install.json). Both modes use the same preparation logic. Setup fetches components; Core publishes the managed plan, receipt and rollback journal. |
| Archive integrity and local reader selection | [Archive library](../modules/Theme-Studio/theme_archives.py), [pack inventory](../modules/Theme-Studio/packs.json) and [source mirror](SOURCES.md). The administrator never executes an archive’s setup script. User-selected family builds run in a separate sandbox. |
| Display detection, local rendering, reuse and slideshow XML | [Wallpaper engine](../modules/Theme-Studio/wallpapers.py) and [GNOME catalog](../modules/Theme-Studio/wallpaper_catalog.py). |
| Appearance, recovery and CLI | [Studio engine](../modules/Theme-Studio/studio.py), [presets](../modules/Theme-Studio/presets.py), [GTK styles](../modules/Theme-Studio/gtk4_styles.py) and [GNOME extensions](../modules/Theme-Studio/gnome_extensions.py). |
| Windows and galleries | [GTK application](../modules/Theme-Studio/studio_gtk.py), [gallery controls](../modules/Theme-Studio/gallery_gtk.py) and [terminal controls](../modules/Theme-Studio/terminal_gtk.py). UI actions use the same operations as the CLI. |
| Fonts, prompts and sounds | [Terminal assets](../modules/Theme-Studio/terminal_assets.py), [terminal transactions](../modules/Theme-Studio/terminal_themes.py) and [event sounds](../modules/Theme-Studio/sound_themes.py). Terminal Undo is independent of desktop Undo. |

## Payload contract

The [payload directory](../payload/) is the source of installable collections. Keep code, schemas, UI previews, launcher artwork, documentation and tests outside it. Do not recompress existing archives inside another archive.

- [Wallpapers](../payload/wallpaper/): the installer renders 87 RTD backgrounds and 846 pictures in 11 categories from local masters. Plus98 (19) and Classic (2) remain independent ZIPs.
- [sound](../payload/sound/): the 22 original event clips and 296 Plus! clips are separate verified ZIPs. [Icons](../payload/icon/), [GTK](../payload/gtk/) and [Plasma](../payload/kde/) contain buildable source archives or verified data packs. [Fonts](../payload/font/) and [Starship](../payload/bash/) are opt-in.
- For flat media ZIPs, use regular files with plain basenames, Unix mode 100644, a fixed timestamp and maximum Deflate compression. Check extracted bytes against the originals and update the count and SHA-256 in the pack inventory. Do not commit the loose inputs.

### Maintaining the offline library

The [JPEG and PNG masters](../payload/wallpaper/masters/) are independent Git objects grouped by category. Wrapping a category in another archive saves little, but makes every edit a large download. The [manifest](../payload/wallpaper/manifest.json) maps stable public names to 919 masters for 933 entries. The optional `source` mapping shares artwork or preserves an old filename extension. Keep the public name stable: favorites, OS Looks and GNOME XML use it.

1. Choose a full-quality source, verify its provenance, normalize orientation and remove private metadata. Do not upscale a previously sized output.
2. Place the original in its category. For a new name add its entry with a 64-digit zero placeholder hash and increment the category count. Optional `focus` coordinates run from 0 to 1 from the top left. For a shared image set `source` to an existing category/file instead of copying it.
3. With Pillow installed, refresh and check the index. Review the diff before publishing.

```bash
python3 -B modules/Theme-Studio/dev/rebuild_sources.py --wallpapers
RTD_TEST_ARCHIVES=1 python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_wallpapers.py
```

The [renderer](../modules/Theme-Studio/wallpaper_render.py) copies exact matches when the format agrees. Otherwise it crops around the focus (center by default) and resamples with Lanczos. If filling would discard over 35% of the composition or enlarge it more than 1.5×, it places the complete image over a soft backdrop. This preserves subject proportions on ultrawide and portrait displays. Bump the renderer version when changing output semantics. Primary physical size comes from Mutter including rotation, XRandR or a connected display, with a 1920×1080 fallback. Set `RTD_WALLPAPER_SIZE=1366x768` for unattended targets.

## Update and rollback

1. Both bootstraps start a shallow filtered clone of **main** and fetch the installer first. The managed descriptor declares the incremental checkout phase. The installer indexes regular files from the existing installation into a private, temporary Git object directory. Git reuses only objects whose IDs match the new tree. Missing and changed blobs come from the selected origin. Bootstrap files and Git metadata are still requested. A server without filtering support can send the full snapshot.
2. Normal installs retain all bundled payloads, including verified archives for future updates. Temporary checkout objects are discarded, not kept as a second payload or referenced across rollbacks. The first upgrade from resolution packs must obtain the new masters. Keep space for staging, generated pictures and, for managed installs, the previous release.
3. The installer checks source SHA-256, display size, rendering recipe and actual output bytes before reusing a picture. It rebuilds slideshow XML against final paths. The original masters never change when the display changes. On a different display, reapply a wallpaper or slideshow in Studio: only the selected items render under the account’s data directory. No download, root access or background monitor is needed. GNOME Settings continues to reference the system catalog built at installation.
4. Managed installations use Core's private staging directory, receipt and rollback journal. Standalone installations check expanded media, generated assets and the Git checkout before replacing anything. Local changes must not be discarded. An interrupted update must not modify the active library.

Run the [validation suite](VALIDATION.md) with full assets before publishing. Exercise fresh and repeated installs with a private `--root`. The second run should report verified reuse. Change the override to exercise offline resizing. Never run these checks against a user’s active desktop.

## Registration and migration

The [Studio descriptor](../modules/Theme-Studio/tools.json) declares the [application icon](../modules/Theme-Studio/Media_files/rtd-theme-studio.svg). Older OEM wallpaper entries remain valid; Studio avoids registering duplicate pictures. On managed upgrades, launcher refresh can repair recognized legacy shortcuts and media URIs without consuming desktop Undo. [GNOME checks after installation](https://github.com/vonschutter/RTD-Setup/blob/main/docs/GETTING_STARTED.md#verify-theme-studio-after-installation) include the desktop launcher and background catalog.

## Files and recovery

Studio accepts absolute XDG data, config and state paths inside your home. The default locations are:

| Location | Contents |
| --- | --- |
| `~/.local/share/themes/`, `~/.local/share/icons/` | Installed themes, icons and generated Plus! sets |
| `~/.local/share/rtd-theme-studio/` | Wallpapers, saved looks, source notices and terminal assets |
| `~/.local/share/fonts/` | Per-user terminal fonts |
| `~/.config/gtk-3.0/` | Compact headers, Plus! highlights and GTK 3 appearance preferences |
| `~/.config/gtk-4.0/` | GTK 4 overrides and Plus! highlights |
| `~/.local/state/rtd-theme-studio/` | Managed-family registry, desktop snapshots and recovery markers |
| `~/.local/state/rtd-theme-studio/terminal/` | Separate terminal history and recovery markers |
| `~/.local/state/rtd-themes/` | Shared dock and panel preferences and original GTK 4 styles |
| `~/.local/share/applications/rtd-theme-studio.desktop` | Optional personal launcher |
| `~/.local/share/rtd-theme-studio/slideshows/` | Generated XML, not copies of personal photos |
| `~/.local/share/sounds/` | Materialized per-account sound schemes |
| `~/.config/autostart/rtd-studio-sound.desktop` | Optional login playback |
| `~/.local/share/nautilus-python/extensions/rtd_live_files.py` | Optional link to Studio’s Files provider |

Shared data lives under `/opt/rtd/themes`. The originals live in `payload/wallpaper/masters/` and rendered RTD backgrounds in `wallpaper/`; `assets/icons/`, `assets/sounds/` and `assets/wallpapers/` hold the generated icon variants, Plus! sound sets and selected resolution. The component receipt is `assets/receipt.json`. Check the **RTD** and **RTD Collections** links in `/usr/share/backgrounds/`, Plasma links in `/usr/share/wallpapers/`, and `/usr/share/gnome-background-properties/rtd-themes.xml`.

## Diagnostics

**Start here for an update failure.** Find the last successful step in `/var/log/rtd/setup.log`. Download problems belong to the initial checkout; rendering uses only local files. Do not delete the working installation.

- **Another installation is running (exit 75):** Let the first run finish. Check its outcome in the original window or Setup log before retrying. If it already installed the desired selection, no further action is needed. Never delete an active lock.
- **Download failed:** check access to `github.com` and `raw.githubusercontent.com`. Public Themes checkouts do not require a GitHub login. Fix connectivity and retry the normal updater. If a shipped checksum fails, restore the matching archive or repair the installation rather than bypassing verification.
- **Local changes detected:** back up modified files outside the installation. Do not edit the receipt or remove the working tree to bypass ownership checks. A failed standalone registration restores previous files.
- **Stale paths after migration:** run `rtd-theme-studio migrate-launchers` in the user session. It repairs recognized RTD entries, wallpaper URIs and Start icons, not arbitrary personal launchers. Saved combinations and Undo also resolve known moved media paths.
- **Build or activation:** WhiteSur needs `glib-compile-resources` and `xmllint`. Source themes may need Sass, Murrine or GNOME extra themes. “Extension activation pending” means the settings were saved without verified activation, not that the requested extension is necessarily running. A reported activation failure instead triggers rollback.
- **Interrupted change:** keep the state directory. Use [the correct recovery action](README.md#library-and-recovery) for desktop or terminal state. If Undo references an asset you removed, reinstall it before retrying.

Read-only checks on an installed system:

```bash
python3 -I -B "$(dirname "$(readlink -f "$(command -v rtd-theme-studio)")")/install_support.py" --check
rtd-theme-studio shell-status
rtd-theme-studio live-files status
```

Run the Shell check **before** reapplying a theme. `selected` is the saved name; `expected_stylesheet` is the first matching file, not a live measurement. `shadowed_stylesheets` lists lower-priority copies. User Themes searches `~/.themes`, the user data directory, system theme directories and system mode CSS in order. Check `loaded_extension`, `active`, `extension_error`, `conflicting_extensions` and, when available, `recent_theme_loads`. Multiple copies on disk do not imply simultaneous activation.

The optional [unlock check](../modules/Theme-Studio/unlock-recovery/extension.js) runs once, 1.5 seconds after returning to the desktop on supported GNOME versions. It reads the **current** User Themes selection and reloads a mismatch only if User Themes is active. It neither maintains a second choice nor changes the lock screen.

## Further references

[Command examples and automation](COMMANDS.md) · [Test procedures](VALIDATION.md) · [Source mirror](SOURCES.md) · [Icon packs](ICONS.md) · [Artwork](ARTWORK.md) · [Upstream projects and licensing](REFERENCES.md) · [RTD Setup architecture](https://github.com/vonschutter/RTD-Setup/blob/main/docs/ARCHITECTURE.md)
