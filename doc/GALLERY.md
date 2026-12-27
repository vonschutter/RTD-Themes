# RTD Themes in GNOME

[RTD Themes](../README.md) · [Theme Studio](../modules/Theme-Studio/README.md)

The desktop screenshots show **GNOME Shell 50.1** running on a 1600 × 1000 virtual display. Files and Tilix are open in the same positions so you can compare window controls, folder icons, the panel and the dock. The terminal colors are separate selections. Select a screenshot to see it at full size.

[OS layouts](#os-look) · [Before and after](#keep-the-layout-change-the-colors) · [18 Plus! wallpapers](#plus-98-palettes) · [Community look](#a-community-look) · [Titus prompts](#titus-prompts) · [Terminal colors](#terminal-palettes)

## OS Look

In **Theme Studio → OS Look**, choose **Apply OS Look** on the card you want. The short names below also work with `rtd-theme-studio apply-os`.

| Light | Dark |
| --- | --- |
| [![Windows 95 Classic Light: teal desktop, gray taskbar and Chicago95 icons](image/README/classic-light.jpg)](image/README/classic-light.jpg) | [![Windows 95 Classic Dark: dark teal desktop, charcoal windows and separate taskbar entries](image/README/classic-dark.jpg)](image/README/classic-dark.jpg) |
| **Windows 95 Classic** · `classic-light` | `classic-dark` · RTD’s dark adaptation |
| [![Windows 10 Light: pale taskbar, blue wallpaper and yellow folders](image/README/win10-light.jpg)](image/README/win10-light.jpg) | [![Windows 10 Dark: dark window headers, grouped taskbar icons and right-hand controls](image/README/win10-dark.jpg)](image/README/win10-dark.jpg) |
| **Windows 10** · `win10-light` | `win10-dark` |
| [![Mac Light: Mojave daylight wallpaper, left-hand window buttons and centered dock](image/README/mac-light.jpg)](image/README/mac-light.jpg) | [![Mac Dark: Mojave at night with dark WhiteSur windows and a centered dock](image/README/mac-dark.jpg)](image/README/mac-dark.jpg) |
| **Mac** · `mac-light` | `mac-dark` |

## Keep the layout, change the colors

Start with **Mac · Dark**. In the **Plus!** tab apply **Falling Leaves**. The wallpaper, highlights and folder icons change. The dock, left-hand window buttons and Violet terminal palette stay in place.

| Mac · Dark | Mac · Dark with Falling Leaves |
| --- | --- |
| [![Before: blue WhiteSur folders on a night desert background](image/README/mac-dark.jpg)](image/README/mac-dark.jpg) | [![After: autumn leaves, orange folders and the same dock and terminal](image/README/falling-leaves.jpg)](image/README/falling-leaves.jpg) |

```bash
rtd-theme-studio apply-os mac-dark
rtd-theme-studio apply-plus falling-leaves
```

To remove just the last change, run `rtd-theme-studio undo` before applying another desktop look.

## Plus! 98 palettes

These thumbnails show the **wallpapers**, not full desktops. Select one to open the full-resolution image. Use the ID below it with `rtd-theme-studio apply-plus`, for example `rtd-theme-studio apply-plus jazz`.

| **Architecture** | **Cathy** | **Cityscape** |
| --- | --- | --- |
| [![Architecture wallpaper](image/README/plus98/architecture.jpg)](../modules/Theme-Studio/Media_files/plus98/architecture.jpg) | [![Cathy wallpaper](image/README/plus98/cathy.jpg)](../modules/Theme-Studio/Media_files/plus98/cathy.jpg) | [![Cityscape wallpaper](image/README/plus98/cityscape.jpg)](../modules/Theme-Studio/Media_files/plus98/cityscape.jpg) |
| `architecture` · Blue | `cathy` · Pink | `cityscape` · Purple |

| **Corbis Photography** | **Doonesbury** | **Falling Leaves** |
| --- | --- | --- |
| [![Corbis Photography wallpaper](image/README/plus98/corbis.jpg)](../modules/Theme-Studio/Media_files/plus98/corbis.jpg) | [![Doonesbury wallpaper](image/README/plus98/doonesbury.jpg)](../modules/Theme-Studio/Media_files/plus98/doonesbury.jpg) | [![Falling Leaves wallpaper](image/README/plus98/falling-leaves.jpg)](../modules/Theme-Studio/Media_files/plus98/falling-leaves.jpg) |
| `corbis` · Yellow | `doonesbury` · Green | `falling-leaves` · Orange |

| **Fashion** | **FoxTrot** | **Garfield** |
| --- | --- | --- |
| [![Fashion wallpaper](image/README/plus98/fashion.jpg)](../modules/Theme-Studio/Media_files/plus98/fashion.jpg) | [![FoxTrot wallpaper](image/README/plus98/foxtrot.jpg)](../modules/Theme-Studio/Media_files/plus98/foxtrot.jpg) | [![Garfield wallpaper](image/README/plus98/garfield.jpg)](../modules/Theme-Studio/Media_files/plus98/garfield.jpg) |
| `fashion` · Pink | `foxtrot` · Yellow | `garfield` · Orange |

| **Geometry** | **Horror Channel** | **Jazz** |
| --- | --- | --- |
| [![Geometry wallpaper](image/README/plus98/geometry.jpg)](../modules/Theme-Studio/Media_files/plus98/geometry.jpg) | [![Horror Channel wallpaper](image/README/plus98/horror.jpg)](../modules/Theme-Studio/Media_files/plus98/horror.jpg) | [![Jazz wallpaper](image/README/plus98/jazz.jpg)](../modules/Theme-Studio/Media_files/plus98/jazz.jpg) |
| `geometry` · Blue | `horror` · Slate | `jazz` · Teal |

| **Peanuts** | **PhotoDisc** | **Rock ’n’ Roll** |
| --- | --- | --- |
| [![Peanuts wallpaper](image/README/plus98/peanuts.jpg)](../modules/Theme-Studio/Media_files/plus98/peanuts.jpg) | [![PhotoDisc wallpaper](image/README/plus98/photodisc.jpg)](../modules/Theme-Studio/Media_files/plus98/photodisc.jpg) | [![Rock ’n’ Roll wallpaper](image/README/plus98/rock-n-roll.jpg)](../modules/Theme-Studio/Media_files/plus98/rock-n-roll.jpg) |
| `peanuts` · Yellow | `photodisc` · Orange | `rock-n-roll` · Red |

| **Science Fiction** | **Windows 98** | **World Traveler** |
| --- | --- | --- |
| [![Science Fiction wallpaper](image/README/plus98/science-fiction.jpg)](../modules/Theme-Studio/Media_files/plus98/science-fiction.jpg) | [![Windows 98 wallpaper](image/README/plus98/windows-98.jpg)](../modules/Theme-Studio/Media_files/plus98/windows-98.jpg) | [![World Traveler wallpaper](image/README/plus98/world-traveler.jpg)](../modules/Theme-Studio/Media_files/plus98/world-traveler.jpg) |
| `science-fiction` · Purple | `windows-98` · Blue | `world-traveler` · Teal |

[Artwork sources and prompts](../modules/Theme-Studio/Media_files/plus98/ARTWORK.md)

## A community look

**Looks → Aurora Light** pairs Orchis and Tela with a blue accent and a generated wallpaper. This is a full look, not a Plus! palette. Switching to it from Mac restores the previous layout preferences and puts the window controls back on the right. Tilix is shown separately with **Paper** selected.

[![Aurora Light applied in GNOME with blue folders and the Paper terminal palette](image/README/aurora-light.jpg)](image/README/aurora-light.jpg)

## Titus prompts

These are live Bash sessions with **GNOME Dark** and **DroidSansM Nerd Font, 10 pt**. Both prompts show the same information. Only the ends of the bar change.

### Starship · Titus Rounded

![Rounded Bash prompt at home, then in a Node.js repository before and after staging package.json](image/README/terminal/bash-titus-rounded.png)

### Starship · Titus Sharp

![Pointed Bash prompt showing the same Git branch, status change, Node.js version and time](image/README/terminal/bash-titus-sharp.png)

**Reading the prompt:** At home, `~` sits between the username and clock. After `cd demo`, Starship finds the Git branch `main` and the Node.js version. The `?` marks an untracked file. After `git add package.json`, it becomes `+` because the file is staged. The green `A` below is output from `git status --short`, not another prompt segment.

[Apply either prompt](../modules/Theme-Studio/README.md#titus-prompts) · [Fix missing symbols](../modules/Theme-Studio/README.md#terminal-troubleshooting)

## Terminal palettes

The [Titus examples above](#titus-prompts) use **GNOME Dark**. The other six palettes appear below with **Starship · Developer** in the Studio preview. You can mix any palette with any prompt. Choose the prompt first, then [adjust the colors and font](../modules/Theme-Studio/README.md#terminal).

| Midnight | Copper |
| --- | --- |
| ![Midnight: blue-black background with mint and sky blue text](image/README/terminal/midnight.png) | ![Copper: brown background with warm orange and green text](image/README/terminal/copper.png) |

| Moss | Violet |
| --- | --- |
| ![Moss: deep green background with pale green and blue text](image/README/terminal/moss.png) | ![Violet: dark purple background with pink and lavender accents](image/README/terminal/violet.png) |

| Paper | Classic |
| --- | --- |
| ![Paper: cream background with dark text](image/README/terminal/paper.png) | ![Classic: black background and traditional ANSI colors](image/README/terminal/classic.png) |

See [all eight Theme Studio tabs](../modules/Theme-Studio/README.md).
