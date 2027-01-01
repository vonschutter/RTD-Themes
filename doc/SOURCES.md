# Theme Studio source mirror

The [gtk](../payload/gtk/) and [icon](../payload/icon/) directories hold the verified XZ archives for the 16 GTK and 16 buildable icon families in the [Studio catalog](../modules/Theme-Studio/catalog.json). The [source manifest](../modules/Theme-Studio/sources.json) records the source repository, Git revision and SHA-256 of every archive. The manifest stays next to Studio’s catalog in both standalone and managed installations. The Win11 pack in `payload/icon/` is shared by the installer, Customize and Plus! instead of storing a second source tree.

Studio reuses installed families first. For a new installation it checks that the local repository and revision match the catalog and verifies the archive checksum before extraction. It refuses to open a corrupt archive. If a family has no matching local archive, Studio can still fetch that pinned commit from GitHub. All installations use the same bounded extraction, link checks and network-isolated builds. No archive installer runs as root.

These are theme sources, not preinstalled packages. The distro build tools and version-compatible GNOME Shell extensions are separate dependencies. The Windows and Classic packs already have their own [bundled archives](../modules/Theme-Studio/packs.json).

Missing catalog sources are cached by repository and revision under `$XDG_CACHE_HOME/rtd-theme-studio/gtk` or `icon`. Other verified downloads use `font` and `bash` there. The cache defaults to `~/.cache` and is disposable. A damaged shipped archive fails integrity checking rather than silently switching sources.

The GTK data packs live in `payload/gtk/packs/`. Legacy OS looks still use their compatibility pack. The Pop dark variant contains local copies of its two GTK 3 resources so that it does not need links outside its own theme. Avengers uses the existing data assets; the bundled setup scripts are not executed. The Win11 pack provides one source of folder artwork. WhiteSur's installed icon variants and its independently buildable source profile have different contents.

## Provenance and maintenance

The source URL for a manifest entry is `https://github.com/<repository>/tree/<revision>`. Upstream authors retain their rights; consult each archive's license and attribution files. BeautyLine keeps notices inside its variants. Tela Circle contains [upstream credits](https://github.com/vinceliuice/Tela-circle-icon-theme/blob/ee3cf47bcb05c3d99a0860b54254d2ff3d1d2c69/AUTHORS) but no standalone license file; [Arch's package metadata](https://archlinux.org/packages/extra/any/tela-circle-icon-theme-standard/) identifies GPL-3.0-or-later. Studio copies the GPLv3 section of [LICENSE](../LICENSE) into the installed notices.

The repacker drops non-runtime previews, redundant release binaries, documentation directories, unrelated icon trees in GTK sources and optional extras in the Fausto themes. It normalizes timestamps and translates BeautyLine's known absolute links to relative links. It does not execute downloaded code. Review upstream sources and licenses when changing a pin.

To refresh the mirror from a checkout with Python 3 and curl:

```bash
python3 modules/Theme-Studio/dev/rebuild_sources.py --jobs 2
python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_offline_sources.py
```

Review the manifest and archive changes together. Source digests are for local integrity, not upstream signatures. Test installation with an empty disposable home before publishing.
