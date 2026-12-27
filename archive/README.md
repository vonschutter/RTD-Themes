# Theme Studio source mirror

This directory contains an XZ-compressed source tarball for each of the 16 GTK and 17 icon families in the [Studio catalog](../modules/Theme-Studio/catalog.json). The [manifest](manifest.json) records the source repository, Git revision and SHA-256 of every archive. On installed desktops the directory is under `/opt/rtd/themes/archive`.

Studio reuses installed families first. For a new installation it checks that the local repository and revision match the catalog and verifies the archive checksum before extraction. It refuses to open a corrupt archive. If a family has no matching local archive, Studio can still fetch that pinned commit from GitHub. All installations use the same bounded extraction, link checks and network-isolated builds. No archive installer runs as root.

These are theme sources, not preinstalled packages. The distro build tools and version-compatible GNOME Shell extensions are separate dependencies. The Windows and Classic packs already have their own [bundled archives](../modules/Theme-Studio/packs.json).

## Provenance and maintenance

The source URL for a manifest entry is `https://github.com/<repository>/tree/<revision>`. Upstream authors retain their rights; consult each archive's license and attribution files. BeautyLine keeps notices inside its variants. Tela Circle contains [upstream credits](https://github.com/vinceliuice/Tela-circle-icon-theme/blob/ee3cf47bcb05c3d99a0860b54254d2ff3d1d2c69/AUTHORS) but no standalone license file; [Arch's package metadata](https://archlinux.org/packages/extra/any/tela-circle-icon-theme-standard/) identifies GPL-3.0-or-later. A [GPLv3 copy](GPL-3.txt) is included here.

The repacker drops non-runtime previews, redundant release binaries, documentation directories, unrelated icon trees in GTK sources and optional extras in the Fausto themes. It normalizes timestamps and translates BeautyLine's known absolute links to relative links. It does not execute downloaded code. Review upstream sources and licenses when changing a pin.

To refresh the mirror from a checkout with Python 3 and curl:

```bash
python3 archive/rebuild.py --jobs 2
python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_offline_sources.py
```

Review the manifest and archive changes together. Source digests are for local integrity, not upstream signatures. Test installation with an empty disposable home before publishing.
