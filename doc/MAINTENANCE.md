# Theme Studio Plus! maintenance map

**Start here for an update failure.** Find the last successful step in `/var/log/rtd/setup.log`. A successful Themes checkout followed by a “promisor remote” error during wallpaper preparation means Git needed a missing archive *after* cloning. It does not by itself mean the user needs a GitHub account. Do not delete the working installation.

## Ownership

| Operation | Where to change it |
| --- | --- |
| Bootstrap, pipe input, administrator switches | [plus-themes.sh](../plus-themes.sh) dispatches to Studio or the installer. Only bootstrap code should run before a checkout exists. |
| Prepare shared resources and registrations | [Installer](../modules/installer/install.py) and [component description](../modules/installer/install.json). Both modes use the same preparation logic. Setup fetches components; Core publishes the managed plan, receipt and rollback journal. |
| Archive integrity and local reader selection | [Archive library](../modules/Theme-Studio/theme_archives.py), [pack inventory](../modules/Theme-Studio/packs.json) and [source mirror](SOURCES.md). The administrator never executes an archive’s setup script. User-selected family builds run in a separate sandbox. |
| Display detection, pack selection, reuse and slideshow XML | [Wallpaper engine](../modules/Theme-Studio/wallpapers.py) and [GNOME catalog](../modules/Theme-Studio/wallpaper_catalog.py). |
| Appearance, recovery and CLI | [Studio engine](../modules/Theme-Studio/studio.py), [presets](../modules/Theme-Studio/presets.py), [GTK styles](../modules/Theme-Studio/gtk4_styles.py) and [GNOME extensions](../modules/Theme-Studio/gnome_extensions.py). |
| Windows and galleries | [GTK application](../modules/Theme-Studio/studio_gtk.py), [gallery controls](../modules/Theme-Studio/gallery_gtk.py) and [terminal controls](../modules/Theme-Studio/terminal_gtk.py). UI actions use the same operations as the CLI. |
| Fonts, prompts and sounds | [Terminal assets](../modules/Theme-Studio/terminal_assets.py), [terminal transactions](../modules/Theme-Studio/terminal_themes.py) and [event sounds](../modules/Theme-Studio/sound_themes.py). Terminal Undo is independent of desktop Undo. |

## Payload contract

The [payload directory](../payload/) is the source of installable collections. Keep code, schemas, UI previews, launcher artwork, documentation and tests outside it. Do not recompress existing archives inside another archive.

- [wallpaper](../payload/wallpaper/): RTD (87), Plus98 (19) and Classic (2) ZIPs contain original files. The [manifest](../payload/wallpaper/manifest.json) covers ten display sizes of the **same 846 pictures**, not ten separate galleries. Each 7-Zip Ultra shard has one top-level directory matching its stem, then category and image. Keep shards under 96 MiB.
- [sound](../payload/sound/): the 22 original event clips and 296 Plus! clips are separate verified ZIPs. [Icons](../payload/icon/), [GTK](../payload/gtk/) and [Plasma](../payload/kde/) contain buildable source archives or verified data packs. [Fonts](../payload/font/) and [Starship](../payload/bash/) are opt-in.
- For flat media ZIPs, use regular files with plain basenames, Unix mode 100644, a fixed timestamp and maximum Deflate compression. Check extracted bytes against the originals and update the count and SHA-256 in the pack inventory. Do not commit the loose inputs.
- For a resolution change, update the per-archive SHA-256 and the image digest together. The latter is SHA-256 of Python’s `json.dumps(mapping, sort_keys=True).encode()`, mapping each relative POSIX image path to its SHA-256 hex digest. Generated slideshow XML is excluded. All sizes must have identical relative image names and category counts.

## Update and rollback

1. Setup or the standalone bootstrap checks out **main** without `payload/*/variants/`. The installer selects the nearest resolution by size and aspect ratio. A complete developer checkout works offline.
2. On update, only regular pictures from the expected categories enter private staging. The installer checks the resulting names and bytes against the new manifest, not just the old receipt. A match needs no pack download. The installer always regenerates slideshow XML using final installed paths.
3. For a missing size, public sparse checkouts fetch individual files over HTTPS with bounded retries, then fall back to noninteractive Git. Local source mirrors use Git without contacting GitHub. Every pack is checked against the selected checkout before extraction; the resulting image set is verified too. An unavailable or corrupt pack stops publication.
4. The original background, preset and event paths remain valid. Managed installations receive expanded files through Core’s private staging directory. Standalone installations record their hashes separately from Git. New or modified local files must not be discarded. Use Setup for managed updates and rollback, never edit its receipt by hand.

Run the [validation suite](../modules/Theme-Studio/VALIDATION.md) with full archives before publishing. Exercise fresh and repeated installs with `RTD_WALLPAPER_SIZE=1920x1200` and a private `--root`. The second run should report verified reuse. Change the override to exercise reselection. Never run these checks against a user’s active desktop.
