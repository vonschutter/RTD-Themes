# Bundled icon themes

The [shared installer](../modules/installer/install.py) used by standalone Themes and RTD Setup checks the SHA-256 digest of every archive against [packs.json](../modules/Theme-Studio/packs.json). It extracts the artwork without running any install scripts from the archives.

| Family | Variants in **Customize** |
| --- | --- |
| Arc and Chicago95 | `Arc-icon-theme`, `Chicago95` |
| Flatery | Dark, Black Dark, Indigo Dark and Teal Dark |
| WhiteSur | Default, green, grey, nord, orange, pink, purple, red and yellow, each in light and dark |
| Vimix | Default, Amethyst, Beryl, Black, Doder, Ruby and White, each in light and dark |
| Windows | `Windows-10-Icons`, `Windows-11-Icons` |

The installer links each theme from `/usr/share/icons` to its artwork under `/opt/rtd/themes/assets/icons`. If the name is already in use, look for the variant prefixed with `RTD-`. The [separate Studio source catalog](SOURCES.md) is available for per-user builds.

## Classic 95 icon source

[Chicago95-icons.7z](../payload/icon/Chicago95-icons.7z) bundles the [Chicago95 icon theme by Grassmunk and contributors](https://github.com/grassmunk/Chicago95/tree/5da19b8b1e2a886ebf6628403023d5fac3acc3ee/Icons/Chicago95)
at commit `5da19b8b1e2a886ebf6628403023d5fac3acc3ee`. The upstream README lists GPL-3.0+/MIT. The archive includes the upstream README, credits, GPLv3 text and a source note.

The package contains the base icon set, not the full desktop theme. Internal links are materialized so extractors that skip chained links still install the icons. The package adds modern GNOME application aliases (including Settings, Papers and Loupe) and falls back to Yaru, Adwaita and hicolor. No installer, upstream icon cache or build scripts are included. The archive digest is pinned in [packs.json](../modules/Theme-Studio/packs.json).

## Win11 and Plus!

The Win11 pack is the [Win11 icon theme by yeyushengfan258](https://github.com/yeyushengfan258/Win11-icon-theme), based on Yaru. The bundled archive includes its AUTHORS and GPLv3 COPYING files. The [Plus! renderer](../modules/Theme-Studio/presets.py) adapts the folder gradients and file-manager and device colors from those SVGs. It keeps the original geometry and includes the notices in each generated icon set. All other icons come from the base theme and its fallbacks.

A full install shares the existing Win11 pack. Running Studio directly from a checkout can instead deploy the verified archive in the user’s icon directory. The folder preview uses the same generic SVG as the pack and does not require installing anything.
