# RTD-Themes configuration files

Read the documentation at the top of each JSON file for its purpose, consumers and an example. JSON does not support comments. In command descriptors, Core reserves only the top-level `_documentation` object for explanatory text. All other keys must name public commands.

## Installation

[install.json](../modules/installer/install.json) describes the installation prefix, required paths, public commands, asset preparation and exclusions. Both standalone and managed installations use the same component installer. Change source declarations here, not in a local installation receipt.

## Studio inputs

The family catalog remains an array for existing readers. Its file-wide notes are in the first record, not a separate selectable family. GNOME Shell uses its native `description` field. The source archive builder writes the documentation in `sources.json` on every rebuild.

| File | What reads it and what to preserve |
| --- | --- |
| [catalog.json](../modules/Theme-Studio/catalog.json) | Studio lists theme families and profiles. Keep identifiers stable; saved selections refer to them. |
| [packs.json](../modules/Theme-Studio/packs.json) | The archive reader maps bundled assets to families and checks content against the recorded digests. |
| [sources.json](../modules/Theme-Studio/sources.json) | Source preparation records the repository, upstream revision and SHA-256 for each offline family. Review archive and metadata updates together. |
| [terminal_fonts.json](../modules/Theme-Studio/terminal_fonts.json) | The terminal installer resolves a family, download base and expected digest for each font and licence file. |
| [titus.toml](../modules/Theme-Studio/titus.toml) | Starship reads the selected prompt layout. Backslashes and line breaks inside the format string are significant. |
| [metadata.json](../modules/Theme-Studio/unlock-recovery/metadata.json) | GNOME Shell uses the recovery extension UUID, compatible versions and session modes. The extension must remain user-session only. |
| [manifest.json](../payload/wallpaper/manifest.json) | Wallpaper categories, stable filenames, optional shared sources and focal points, and a SHA-256 for each original. See [maintenance](MAINTENANCE.md#maintaining-the-offline-library). |

Validate from the checkout with `python3 -B -m unittest discover -s modules/Theme-Studio/tests`. Do not replace missing or mismatched checksums merely to make validation pass.

## Desktop resources

The [GTK 4 styles](../modules/Theme-Studio/gtk4/) are input fragments, not global desktop settings. `compact.css` sets title bar spacing and `compact-controls.css` adjusts the controls inside it. `classic.css`, `legacy.css`, `luna.css` and `windows10.css` supply the matching window treatments. Test the selected look and Undo together; leave user-authored rules outside Studio's managed blocks.

The [legacy desktop entry](../modules/Theme-Studio/rtd-theme-studio.desktop.legacy) records the historical launcher format for migration. It is not the source of the current menu registration.

## Command registration

Each command key in a module descriptor names a command in the same directory. An empty object registers a command without supplying desktop metadata. Graphical entries can specify a display name, argument list and module-relative icon. Keep arguments as separate array elements. Check any companion file (`requires`), runtime capabilities (`needs`) and desktop restriction (`only`) before changing a launcher.

| Descriptor | Registered commands |
| --- | --- |
| [Theme-Studio/tools.json](../modules/Theme-Studio/tools.json) | `rtd-theme-studio` |
