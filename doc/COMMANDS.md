# Theme Studio Plus! command reference

[Illustrated guide](../modules/Theme-Studio/README.md) · [Engineering and architecture](MAINTENANCE.md) · [Install or update](../README.md#install-rtd-themes)

Run Studio **without sudo**, in the desktop account you want to change. These are individual examples, not an installation script. An apply command changes your account immediately. Use **either** the installed command **or** the checkout version.

| Open                            | Installed command               | From this checkout                       |
| ------------------------------- | ------------------------------- | ---------------------------------------- |
| Theme Studio Plus! on GNOME           | `rtd-theme-studio`            | `./plus-themes.sh --studio`            |
| Studio’s interactive text menu | `rtd-theme-studio --terminal` | `./plus-themes.sh --studio --terminal` |

For any command below, you can replace `rtd-theme-studio` with `./plus-themes.sh --studio`. Use `--help` or a subcommand’s `--help` for the installed syntax.

> **Two different commands:** `rtd-theme-studio --terminal` opens a numbered menu. The top-level `./plus-themes.sh --terminal` installs shared Nerd Fonts and Starship. When started as a desktop user, it also applies a reversible Titus Rounded Bash prompt for that user. As root it installs only the shared assets.

## Find names and IDs

The list commands return JSON. Use a preset or family **ID** with `apply-look`, `apply-os`, `apply-plus` and `install`. Use the **exact installed variant name** with `apply`. The catalog lists build profiles; `managed` lists the families Studio owns.

```bash
rtd-theme-studio list looks --search aurora
rtd-theme-studio list os
rtd-theme-studio list plus --search leaves
rtd-theme-studio list catalog --search orchis
rtd-theme-studio list installed
rtd-theme-studio list managed
rtd-theme-studio list wallpapers --search yosemite
rtd-theme-studio list sounds
rtd-theme-studio list terminal
rtd-theme-studio list fonts --search cascadia
```

## Looks and individual components

Apply a complete Look, or set a layout and add an independent palette. The final Undo reverses only the Plus! change. The two `--no-sounds` flags keep the existing sound scheme and login choice.

```bash
rtd-theme-studio apply-look aurora-light
rtd-theme-studio apply-os mac-dark --no-sounds
rtd-theme-studio apply-plus falling-leaves --tint --no-sounds
rtd-theme-studio undo
```

The command-line Plus! presets are combinations, not a copy of the graphical checkboxes. With no color option, Studio applies artwork and accent highlights. `--tint` adds a soft wash with the artwork; `--tint-only` changes the wash alone. Their older aliases are `--classic-colors` and `--colors-only`, respectively. `--tint-shell` adds a matching panel and menus to the artwork choices. For arbitrary combinations, [use the Plus! checkboxes](../modules/Theme-Studio/README.md#plus-palettes).

```bash
rtd-theme-studio apply-plus jazz --tint-only
rtd-theme-studio clear-plus-colors
rtd-theme-studio apply-plus world-traveler --tint --tint-shell
```

Install first, then choose which parts to apply. Profiles vary by family. Rebuilding replaces Studio-managed variants and local edits inside them. Switch away from active variants before uninstalling.

```bash
rtd-theme-studio install orchis
rtd-theme-studio list installed --search orchis
rtd-theme-studio apply --gtk Orchis-Light
rtd-theme-studio apply --shell Orchis-Dark
rtd-theme-studio apply --shell ''
rtd-theme-studio apply --icons Chicago95 --mode light --accent orange
rtd-theme-studio save-look workday
rtd-theme-studio apply-look workday
```

With `--gtk`, GTK 4 styling is automatic when available. `--gtk4` requires compatible CSS, `--no-gtk4` preserves existing GTK 4 styling, and `--gtk4-theme NAME` chooses a different GTK 4 variant. Other independent options are `--cursor NAME` and `--wallpaper PATH`. Native accents need GNOME 47 or later.

```bash
rtd-theme-studio install orchis --reinstall --profile compact
rtd-theme-studio install win11 --profile all-colors
rtd-theme-studio uninstall dracula
```

## Wallpapers

One file sets a still image. Two or more create a native GNOME slideshow. A category and personal paths can be combined. Keep the originals in place. The fade is part of the interval; zero means an instant change.

```bash
rtd-theme-studio slideshow "$HOME/Pictures/shore.jpg"
rtd-theme-studio slideshow --category 'Ships of the Line' --minutes 30 --fade 5
rtd-theme-studio slideshow --appearance dark --shuffle "$HOME"/Pictures/*.jpg
```

## Sounds

`preview-sound` plays a clip without selecting a new scheme. `apply-sounds` accepts repeated `--clip EVENT FILE` overrides. Omit both login flags to keep your current login choice. The `local` scheme uses a directory of named events. Substitute real paths for these examples.

```bash
rtd-theme-studio preview-sound mystery --event menu-popup
rtd-theme-studio apply-os win10-light --sounds robotz
rtd-theme-studio apply-sounds nature --login
rtd-theme-studio apply-sounds classic --clip dialog-error "$HOME/Sounds/error.wav" --no-login
rtd-theme-studio apply-sounds local --directory "$HOME/bin/LegacyCustomSounds"
rtd-theme-studio reset-sounds
rtd-theme-studio undo
```

`play-login` is the player invoked by Studio’s login action. It follows the active scheme and event-sound setting; it does not install software at login.

## Terminal and fonts

Change the terminal’s default profile or just the prompt. With `apply-terminal`, specify the font and palette explicitly to match the first screenshot in the [terminal guide](../modules/Theme-Studio/README.md#terminal). Omitted options keep their existing settings. Open a new interactive shell after applying or undoing.

```bash
rtd-theme-studio apply-terminal --target gnome-terminal --shell bash \
  --prompt titus-rounded --palette gnome-dark --font droid-regular --size 10
rtd-theme-studio apply-terminal --shell bash --prompt titus-sharp
rtd-theme-studio apply-terminal --target portable --shell zsh --palette violet --prompt compact
rtd-theme-studio apply-terminal --shell bash --prompt remove
rtd-theme-studio undo-terminal
```

Use `--target auto` for detection. Other native targets are `ptyxis` and `tilix`. Portable colors require OSC support; set the font in the emulator. These font commands install assets without applying a terminal profile:

```bash
rtd-theme-studio install-font jetbrains
rtd-theme-studio install-font bundled
rtd-theme-studio install-font cascadia-code
rtd-theme-studio install-font microsoft-core
```

The last option requires interactive license review and system authorization on Debian/Ubuntu. The other examples are per-user.

The RTD **OEM Tweaks → Terminal** switch uses `rtd-theme-studio oem-terminal on`, `status` and `off`. The preset chooses the detected terminal, Bash or Zsh, GNOME Dark, Titus Rounded and, for native profiles, DroidSansM Nerd Font at 10 pt. The switch only undoes its own unchanged preset, not a later manual adjustment. It is independent of the Core login greeting.

## Recovery and integration

| Goal | Command |
| --- | --- |
| Undo the last desktop or sound change | `rtd-theme-studio undo` |
| Restore a desktop change interrupted before completion | `rtd-theme-studio recover` |
| Undo or recover the last terminal change | `rtd-theme-studio undo-terminal` |
| Set aside GTK styles and restore desktop defaults | `rtd-theme-studio reset` |
| Reset using installed Ubuntu Yaru styles | `rtd-theme-studio reset --ubuntu` |
| Inspect, enable or disable live updates in Files | `rtd-theme-studio live-files status`, then use `on` or `off` instead of `status` |
| Inspect Shell theme loading without changing it | `rtd-theme-studio shell-status` |
| Install the optional user extension for unlock recovery | `rtd-theme-studio enable-shell-recovery` |
| Add a personal launcher | `rtd-theme-studio add-launcher` |
| Repair recognized old RTD shortcuts, login entries and moved artwork paths | `rtd-theme-studio migrate-launchers` |
| Retry system prerequisites with authorization | `rtd-theme-studio --setup-dependencies` |

**Reset is a change, not a preview.** It also sets aside pre-existing GTK styles. Use Undo immediately if needed. For permission behavior, installation logs and recovery paths, see [engineering and architecture](MAINTENANCE.md).

## Unattended use

Prefix a command with `--auto` or `--noninteractive`, for example `rtd-theme-studio --noninteractive list installed`. With no command these flags prepare the GUI runtime without opening a window. They cannot open the interactive text menu. Repairs use existing authorization, not a password dialog. The Microsoft license must still be reviewed interactively.

## KDE Plasma

Studio’s graphical controls target GNOME. For **Plasma** only:

1. Run `rtd-theme-studio install-plasma`, or `./plus-themes.sh --install-plasma` in a checkout, without sudo.
2. Open **System Settings → Global Theme**.
3. Choose RTD Crisp, RTD Windows 11 Light or Dark, or WhiteSur and apply it there. Installing the assets does not switch the layout.
