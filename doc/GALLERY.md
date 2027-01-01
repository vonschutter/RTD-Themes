# RTD Themes in GNOME

[RTD Themes](../README.md) · [Theme Studio](../modules/Theme-Studio/README.md)

The six OS Look cards below show Files on Debian GNOME Shell 48.7 at 1366 × 850. They are the same screenshots used in Studio. Select a desktop for a full-size view, or [see Classic Light with the Apps menu open](../modules/Theme-Studio/Media_files/classic-menu.png).

[OS layouts](#os-look) · [Before and after](#keep-the-layout-change-the-colors) · [19 Plus! palettes](#plus-98-palettes) · [Community look](#a-community-look) · [Titus prompts](#titus-prompts) · [Terminal colors](#terminal-palettes)

## OS Look

In **Theme Studio → OS Look**, choose **Apply OS Look** on the card you want. The short names below also work with `rtd-theme-studio apply-os`.

| Light | Dark |
| --- | --- |
| [![Windows 95 Classic Light: teal desktop, gray taskbar and Chicago95 icons](../modules/Theme-Studio/Media_files/os-previews/classic-light.png)](../modules/Theme-Studio/Media_files/os-previews/classic-light.png) | [![Windows 95 Classic Dark: dark teal desktop, charcoal windows and separate taskbar entries](../modules/Theme-Studio/Media_files/os-previews/classic-dark.png)](../modules/Theme-Studio/Media_files/os-previews/classic-dark.png) |
| **Windows 95 Classic** · `classic-light` | `classic-dark` · RTD’s dark adaptation |
| [![Windows 10 Light: pale taskbar, blue wallpaper and yellow folders](../modules/Theme-Studio/Media_files/os-previews/win10-light.png)](../modules/Theme-Studio/Media_files/os-previews/win10-light.png) | [![Windows 10 Dark: dark window headers, grouped taskbar icons and right-hand controls](../modules/Theme-Studio/Media_files/os-previews/win10-dark.png)](../modules/Theme-Studio/Media_files/os-previews/win10-dark.png) |
| **Windows 10** · `win10-light` | `win10-dark` |
| [![Mac Light: Mojave daylight wallpaper, left-hand window buttons and centered dock](../modules/Theme-Studio/Media_files/os-previews/mac-light.png)](../modules/Theme-Studio/Media_files/os-previews/mac-light.png) | [![Mac Dark: Mojave at night with dark WhiteSur windows and a centered dock](../modules/Theme-Studio/Media_files/os-previews/mac-dark.png)](../modules/Theme-Studio/Media_files/os-previews/mac-dark.png) |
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

**Avengers** · A red Plus! palette using the existing GTK pack’s artwork. The original GTK theme is a separate Customize choice.

| Light | Dark |
| --- | --- |
| ![Avengers in light mode](../modules/Theme-Studio/Media_files/plus-previews/avengers-light.jpg) | ![Avengers in dark mode](../modules/Theme-Studio/Media_files/plus-previews/avengers-dark.jpg) |

The following 18 examples show a real GNOME Shell 50.1 desktop at 1600 × 900 with Files, palette-tinted Win11 folder icons, a light or dark window tint, and the optional Shell tint. Select **Light** or **Dark** to enlarge the desktop, or **Wallpaper** to see the background thumbnail. [Download the full-resolution Plus! wallpapers](../payload/wallpaper/Plus98.zip). In Studio, check the parts you want and select **Apply selected**. From the command line, try `rtd-theme-studio apply-plus world-traveler --tint --tint-shell`.

| Palette | Light | Dark |
| --- | --- | --- |
| **Architecture**<br>`architecture`<br>[![Wallpaper](image/README/plus98/architecture.jpg)](image/README/plus98/architecture.jpg) | [![Architecture · light](../modules/Theme-Studio/Media_files/plus-previews/architecture-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/architecture-light.jpg) | [![Architecture · dark](../modules/Theme-Studio/Media_files/plus-previews/architecture-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/architecture-dark.jpg) |
| **Cathy**<br>`cathy`<br>[![Wallpaper](image/README/plus98/cathy.jpg)](image/README/plus98/cathy.jpg) | [![Cathy · light](../modules/Theme-Studio/Media_files/plus-previews/cathy-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/cathy-light.jpg) | [![Cathy · dark](../modules/Theme-Studio/Media_files/plus-previews/cathy-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/cathy-dark.jpg) |
| **Cityscape**<br>`cityscape`<br>[![Wallpaper](image/README/plus98/cityscape.jpg)](image/README/plus98/cityscape.jpg) | [![Cityscape · light](../modules/Theme-Studio/Media_files/plus-previews/cityscape-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/cityscape-light.jpg) | [![Cityscape · dark](../modules/Theme-Studio/Media_files/plus-previews/cityscape-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/cityscape-dark.jpg) |
| **Corbis Photography**<br>`corbis`<br>[![Wallpaper](image/README/plus98/corbis.jpg)](image/README/plus98/corbis.jpg) | [![Corbis Photography · light](../modules/Theme-Studio/Media_files/plus-previews/corbis-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/corbis-light.jpg) | [![Corbis Photography · dark](../modules/Theme-Studio/Media_files/plus-previews/corbis-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/corbis-dark.jpg) |
| **Doonesbury**<br>`doonesbury`<br>[![Wallpaper](image/README/plus98/doonesbury.jpg)](image/README/plus98/doonesbury.jpg) | [![Doonesbury · light](../modules/Theme-Studio/Media_files/plus-previews/doonesbury-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/doonesbury-light.jpg) | [![Doonesbury · dark](../modules/Theme-Studio/Media_files/plus-previews/doonesbury-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/doonesbury-dark.jpg) |
| **Falling Leaves**<br>`falling-leaves`<br>[![Wallpaper](image/README/plus98/falling-leaves.jpg)](image/README/plus98/falling-leaves.jpg) | [![Falling Leaves · light](../modules/Theme-Studio/Media_files/plus-previews/falling-leaves-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/falling-leaves-light.jpg) | [![Falling Leaves · dark](../modules/Theme-Studio/Media_files/plus-previews/falling-leaves-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/falling-leaves-dark.jpg) |
| **Fashion**<br>`fashion`<br>[![Wallpaper](image/README/plus98/fashion.jpg)](image/README/plus98/fashion.jpg) | [![Fashion · light](../modules/Theme-Studio/Media_files/plus-previews/fashion-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/fashion-light.jpg) | [![Fashion · dark](../modules/Theme-Studio/Media_files/plus-previews/fashion-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/fashion-dark.jpg) |
| **FoxTrot**<br>`foxtrot`<br>[![Wallpaper](image/README/plus98/foxtrot.jpg)](image/README/plus98/foxtrot.jpg) | [![FoxTrot · light](../modules/Theme-Studio/Media_files/plus-previews/foxtrot-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/foxtrot-light.jpg) | [![FoxTrot · dark](../modules/Theme-Studio/Media_files/plus-previews/foxtrot-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/foxtrot-dark.jpg) |
| **Garfield**<br>`garfield`<br>[![Wallpaper](image/README/plus98/garfield.jpg)](image/README/plus98/garfield.jpg) | [![Garfield · light](../modules/Theme-Studio/Media_files/plus-previews/garfield-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/garfield-light.jpg) | [![Garfield · dark](../modules/Theme-Studio/Media_files/plus-previews/garfield-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/garfield-dark.jpg) |
| **Geometry**<br>`geometry`<br>[![Wallpaper](image/README/plus98/geometry.jpg)](image/README/plus98/geometry.jpg) | [![Geometry · light](../modules/Theme-Studio/Media_files/plus-previews/geometry-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/geometry-light.jpg) | [![Geometry · dark](../modules/Theme-Studio/Media_files/plus-previews/geometry-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/geometry-dark.jpg) |
| **Horror Channel**<br>`horror`<br>[![Wallpaper](image/README/plus98/horror.jpg)](image/README/plus98/horror.jpg) | [![Horror Channel · light](../modules/Theme-Studio/Media_files/plus-previews/horror-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/horror-light.jpg) | [![Horror Channel · dark](../modules/Theme-Studio/Media_files/plus-previews/horror-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/horror-dark.jpg) |
| **Jazz**<br>`jazz`<br>[![Wallpaper](image/README/plus98/jazz.jpg)](image/README/plus98/jazz.jpg) | [![Jazz · light](../modules/Theme-Studio/Media_files/plus-previews/jazz-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/jazz-light.jpg) | [![Jazz · dark](../modules/Theme-Studio/Media_files/plus-previews/jazz-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/jazz-dark.jpg) |
| **Peanuts**<br>`peanuts`<br>[![Wallpaper](image/README/plus98/peanuts.jpg)](image/README/plus98/peanuts.jpg) | [![Peanuts · light](../modules/Theme-Studio/Media_files/plus-previews/peanuts-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/peanuts-light.jpg) | [![Peanuts · dark](../modules/Theme-Studio/Media_files/plus-previews/peanuts-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/peanuts-dark.jpg) |
| **PhotoDisc**<br>`photodisc`<br>[![Wallpaper](image/README/plus98/photodisc.jpg)](image/README/plus98/photodisc.jpg) | [![PhotoDisc · light](../modules/Theme-Studio/Media_files/plus-previews/photodisc-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/photodisc-light.jpg) | [![PhotoDisc · dark](../modules/Theme-Studio/Media_files/plus-previews/photodisc-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/photodisc-dark.jpg) |
| **Rock ’n’ Roll**<br>`rock-n-roll`<br>[![Wallpaper](image/README/plus98/rock-n-roll.jpg)](image/README/plus98/rock-n-roll.jpg) | [![Rock ’n’ Roll · light](../modules/Theme-Studio/Media_files/plus-previews/rock-n-roll-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/rock-n-roll-light.jpg) | [![Rock ’n’ Roll · dark](../modules/Theme-Studio/Media_files/plus-previews/rock-n-roll-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/rock-n-roll-dark.jpg) |
| **Science Fiction**<br>`science-fiction`<br>[![Wallpaper](image/README/plus98/science-fiction.jpg)](image/README/plus98/science-fiction.jpg) | [![Science Fiction · light](../modules/Theme-Studio/Media_files/plus-previews/science-fiction-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/science-fiction-light.jpg) | [![Science Fiction · dark](../modules/Theme-Studio/Media_files/plus-previews/science-fiction-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/science-fiction-dark.jpg) |
| **Windows 98**<br>`windows-98`<br>[![Wallpaper](image/README/plus98/windows-98.jpg)](image/README/plus98/windows-98.jpg) | [![Windows 98 · light](../modules/Theme-Studio/Media_files/plus-previews/windows-98-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/windows-98-light.jpg) | [![Windows 98 · dark](../modules/Theme-Studio/Media_files/plus-previews/windows-98-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/windows-98-dark.jpg) |
| **World Traveler**<br>`world-traveler`<br>[![Wallpaper](image/README/plus98/world-traveler.jpg)](image/README/plus98/world-traveler.jpg) | [![World Traveler · light](../modules/Theme-Studio/Media_files/plus-previews/world-traveler-light.jpg)](../modules/Theme-Studio/Media_files/plus-previews/world-traveler-light.jpg) | [![World Traveler · dark](../modules/Theme-Studio/Media_files/plus-previews/world-traveler-dark.jpg)](../modules/Theme-Studio/Media_files/plus-previews/world-traveler-dark.jpg) |

[Artwork sources and prompts](ARTWORK.md)

## A community look

**Looks → Aurora Light** pairs Orchis and Tela with a blue accent and a generated wallpaper. This is a full look, not a Plus! palette. Switching to it from Mac restores the previous layout preferences and puts the window controls back on the right. Tilix is shown separately with **Paper** selected.

[![Aurora Light applied in GNOME with blue folders and the Paper terminal palette](image/README/aurora-light.jpg)](image/README/aurora-light.jpg)

### Files window checks

These are real Files windows in a disposable Debian 13 session. The first pair shows the **same running window** after applying Slate Dark and changing GNOME’s appearance setting. No Files extension was enabled. The native controls stay round and the folders keep their slate color.

| Slate Dark · dark preference | Slate Dark · switched to light |
| --- | --- |
| ![Slate Dark in Files](image/README/files-slate-dark.png) | ![Same Files window after switching to light](image/README/files-slate-light-toggle.png) |

These other Looks use the same adaptive tint approach. The selected icon family supplies application and file-type icons.

| Light | Dark |
| --- | --- |
| ![Aurora Light](image/README/files-aurora-light.png) | ![Aurora Dark](image/README/files-aurora-dark.png) |
| ![Graphite Light](image/README/files-graphite-light.png) | ![Graphite Dark](image/README/files-graphite-dark.png) |
| ![Lagoon Light](image/README/files-lagoon-light.png) | ![Ember Dark](image/README/files-ember-dark.png) |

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

See [all ten Theme Studio sections](../modules/Theme-Studio/README.md).
