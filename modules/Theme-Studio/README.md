# RTD Theme Studio

[RTD Themes](../../README.md) · [Local Plus! themes](../theme-manager/README.md) · [Tool Reference](https://github.com/vonschutter/RTD-Core-Admin-Tools/blob/main/docs/TOOLS.md) · [Research and feature mapping](REFERENCES.md)

A GTK4/Libadwaita GNOME appearance studio, inspired by the public LinuxTex ThemeStudio feature description. It provides a visual look gallery, searchable community theme and icon catalogs, a component mixer, saved looks, and reversible user-local changes. It does not contain the paid application's code, screenshots, or wallpapers.

![Theme Studio look gallery](Media_files/preview.png)

## OS Look and Plus!

**OS Look** changes desktop structure. Choose a light or dark version of any of these:

| Look | Applications and Shell | Icons | Layout |
| --- | --- | --- | --- |
| Windows 95 Classic | B00merang Windows 95 or an RTD dark adaptation | Chicago95 | Bottom taskbar, separate windows |
| Windows 10 | B00merang Windows 10 | We10X special | Bottom taskbar, grouped windows |
| Mac | WhiteSur | WhiteSur light or dark | Bottom dock, left-hand window controls |

The previews are layout illustrations. Windows assets use the [verified bundled archives](../../packs.json) and the shared Theme Manager reader, not its profile scripts. Mac uses Studio's pinned GitHub builds when the right WhiteSur variants aren't installed. User Themes styles the Shell. Dash to Panel and Dash to Dock are mutually exclusive; Studio preserves unrelated extensions and saves affected layout preferences for Undo.

![OS Look gallery](Media_files/os-look.png)

**Plus!** is independent of the OS look. The 18 [wallpapers](Media_files/plus98/ARTWORK.md) reinterpret the Plus! 98 lineup rather than redistributing original files. Each palette has a matching set of desktop and folder icons, a native accent on GNOME 47+, and a small selection-color override for compatible GTK 4 apps. Studio chooses a suitable installed cursor, or keeps the current pointer. It does not change the application theme, light/dark mode, Shell theme, layout or extensions. Linked GTK stylesheets are left alone.

![Plus! gallery](Media_files/plus-gallery.png)

Apply **OS Look** first, then **Plus!**. For example, choose Mac Dark and then Falling Leaves to keep the dock and window controls but use autumn colors. Restart open apps to pick up CSS. **Undo last change** restores the last Studio appearance, not an earlier Theme Manager profile. Installed assets stay available.

## Switching full looks

An OS Look, a gallery look or a saved look applies in one undoable operation. Studio restores the dock and panel settings it changed when you leave a layout, without disabling unrelated extensions. Mac uses left-hand controls; other full looks put them on the right. Missing accents and cursors return to their desktop defaults. Plus! palettes and individual component edits do not reset the layout.

Windows 95, Luna, Warp and Solaris use compact GTK 3 and GTK 4 title bars. Toolbars with extra controls, subtitles or larger fonts can grow to fit. Reopen applications to reload the CSS. Switching away removes only RTD's compact block from the GTK 3 stylesheet. Linked personal GTK 3 stylesheets are not replaced.

The categorized GNOME overview persists through changes and resets. Studio adds missing RTD categories without clearing your own folders, names, apps or exclusions. It never resets the entire GNOME settings tree.

## Terminal

![Terminal appearance and font installer](Media_files/terminal.png)

1. Choose your terminal and one of six palettes. Click a swatch to edit the background, foreground, cursor or any of the 16 ANSI colors. **Reset colors** returns to the selected preset. Choose **Keep current** to change only the prompt or font.
2. Select Bash or Zsh and choose **Starship · Developer** (user, host, directory and Git status), **Starship · Compact**, **Classic user@host**, or **Minimal path**. The two built-in prompts do not require Starship. Keep the current prompt to leave shell initialization alone.
3. Choose an installed monospace family or a catalog family and set the font size. **Apply terminal theme** offers to install missing prerequisites and continues with the same selection. Open a new terminal window to load the changes.

Ptyxis, GNOME Terminal and Tilix use the default profile. Ptyxis shares the font across profiles. For other terminals, the portable option emits OSC 4/10/11/12 colors in interactive shells; support depends on the emulator. Set the font in that emulator’s preferences. Switching back to a native palette removes Studio’s portable colors from the selected shell.

Studio adds marked sections to the selected shell’s `.bashrc` or `.zshrc`, never replaces an existing Starship configuration, and refuses to overwrite linked startup files. Prompt changes affect that shell across terminals. **Undo terminal change** restores the last terminal settings or recovers an interrupted terminal update. It preserves edits outside the marked sections and does not use up desktop Undo. Installed fonts, Starship and generated palettes remain available.

### Fonts

**Install fonts** works independently of Apply. Fontconfig checks existing families first. The default option installs the missing fixed-width variants from the [bundled Nerd Font archive](../../font/oem-nerd-fonts-selection.7z) without running its scripts. Choose a single family to save space. All ten together take about 222 MiB.

- **Bundled:** FiraCode, Hack, JetBrainsMono, SauceCodePro, DroidSansM, LiterationMono, NotoMono, NotoSansM, OpenDyslexicM and UbuntuMono Nerd Font Mono.
- **Online, per user:** Microsoft Cascadia Code and Cascadia Mono, plus MesloLGS, CaskaydiaCove and Iosevka Nerd Font Mono. The installer checks pinned SHA-256 values, retains licence files, refreshes Fontconfig and verifies the family. Fonts are stored under `$XDG_DATA_HOME/fonts` (normally `~/.local/share/fonts`).
- **Microsoft Core Fonts for the Web:** a separate, optional Debian/Ubuntu system package including Courier New, Arial and Times New Roman. Requires contrib or multiverse, Internet access and sudo. Review any licence prompt yourself in the terminal. Studio does not accept a licence on your behalf.

Studio reuses a working Starship installation. Otherwise it offers an account-only copy of the bundled x86-64 executable or a checksum-verified upstream release on supported architectures. It does not run the legacy machine-wide Bash installer.

```bash
rtd-theme-studio list terminal
rtd-theme-studio list fonts
rtd-theme-studio install-font bundled
rtd-theme-studio apply-terminal --palette midnight --shell bash --prompt starship --font jetbrains --size 12
rtd-theme-studio apply-terminal --target tilix --palette paper --prompt minimal
rtd-theme-studio undo-terminal
```

From a checkout, use `./plus-themes.sh --studio` in place of `rtd-theme-studio`. The top-level `./plus-themes.sh --terminal` is the **older system-wide installer**, not this tab.

## Missing tools and extensions

Theme Studio rechecks required build tools when installing a source theme. If a compiler or sandbox tool is missing, approve the named native package installation to continue. Only package installation needs administrator authorization. GNOME extension versions and schemas are checked when applying a Shell or layout selection; compatible plugins are installed in the current user's account, not as root.

## Launch

From the checkout:

```bash
./modules/Theme-Studio/rtd-theme-studio
```

After RTD registers the module commands:

```bash
rtd-theme-studio
rtd-theme-studio --terminal
rtd-theme-studio --help
```

Run as your logged-in GNOME desktop user, without sudo. At startup, Studio checks its runtime and GUI bindings. Working installations can open the galleries without first installing build tools or extensions. When resolvable components are missing, it explains what is needed, asks permission, and uses the RTD dependency installer plus the system package manager to install them. Only the dependency helper is elevated, and it exits after installing system packages; downloads, isolated builds, theme copies, and desktop-setting changes run as the logged-in user. An upstream installer's `/output` path is a temporary Bubblewrap staging mount, not root's home or a system theme directory. Existing RTD registration discovers the executable automatically. Use **Library & Recovery → Add Theme Studio to app grid** for a user-local desktop launcher.

## Features

- **30 original RTD looks** pair community GTK/icon families with appearance preferences, native accents where supported, Shell styling where provided, and original 3840×2160 SVG wallpapers. Applying a look installs missing families first. Previews depict the wallpaper/palette, not a screenshot of the resulting desktop.
- **16 GTK families and 17 icon families**, pinned to Git commits. The extra GTK family includes Catppuccin alongside Orchis, WhiteSur, Colloid, Graphite, Fluent, Layan, Qogir, Matcha, Mojave, Nordic, Dracula, Everforest, Gruvbox, Rose Pine, and Tokyo Night.
- **Build profiles** expose supported upstream options, including all colors, compact, compact with all colors, solid, and WhiteSur high-definition. Available profiles depend on the family. Default installation includes the upstream default variants; **Customize** lists the actual installed GTK/Shell/icon/cursor variants. Reset/remove a family before installing it with a different profile.
- **Component mixing** controls GTK3, Shell, icons, installed cursors, light/dark preference, native GNOME accents, and custom wallpapers. Theme names, accent support, and write permissions are checked before appearance changes.
- **GTK4/Libadwaita CSS** is applied automatically when available, including themes backed by GTK resources. Restart open applications. Uncheck the CSS option in Customize or use `--no-gtk4` to leave CSS untouched. Use `--gtk4` to require compatible CSS. Switching to a GTK3-only theme in automatic mode clears the previous RTD override.
- **Saved looks** capture selected components, wallpaper, mode, accent, GTK4 override use, and managed family/build-profile dependencies. Reapplying a saved look installs missing managed families.
- **Undo and crash recovery**, Ubuntu/Yaru reset, distribution-default reset, active-theme protection, and removal restricted to assets installed by this module.
- Both a graphical interface and an interactive terminal menu use the same backend. Scriptable commands emit clear errors and nonzero status on failure; list commands emit JSON.

The paid product advertises exactly 1,057 variants. Its manifest is unavailable publicly; this module does **not** claim that count. Catalog families and build profiles are real upstream integrations, and installed variant totals are measured from disk. Some dark-only families retain their dark artwork even when GNOME's application appearance preference is light.

Gallery previews are rasterized at 560×315 before creating GTK textures.
Applying a look still uses the full-resolution wallpaper. Preview layout dimensions
alone do not limit decoded image memory.

## Requirements

- Linux with GNOME; Python 3.10+ and Python GObject bindings (`gi`, Gio/GLib).
- GUI: GTK4 and Libadwaita introspection bindings and a graphical display.
- Fedora/RHEL resource compiler: `glib2-devel` provides `glib-compile-resources`; `glib2` alone is insufficient. Distribution-packaged User Themes can use the global GLib schema source without an extension-local `schemas/` directory.
- Source builds: Bubblewrap (`bwrap`) with unprivileged namespaces, Bash, standard Unix build tools, and `sassc` for GTK source themes. The sanitized build environment supplies `TERM=dumb` for upstream scripts that use terminal helpers. WhiteSur also requires `glib-compile-resources` and `xmllint`. Some upstream themes require Murrine and gnome-themes-extra for rendering.
- The [local source mirror](../../archive/README.md) contains all 33 families. GitHub is used only if a matching archive is absent. A checksum mismatch stops installation; restore the archive before retrying.
- Shell themes: Studio reuses compatible installed extensions. For a new extension, the running Shell can ask for confirmation, install it from extensions.gnome.org and activate it over D-Bus. Cancel to leave the selection unapplied. Studio checks the live state. If the service is unavailable or a local copy needs replacing, Studio offers a version-matched user install instead. Already loaded updates or files Shell has not discovered may need one new login. No forced restart. Undo restores settings, not the installed files.
- GNOME 47+ for native accent colors. Complete looks retain the existing accent on earlier releases and report that limitation. Explicit unsupported accent requests fail before settings change.

The launcher resolves these requirements through `_rtd_library` on supported Debian/Ubuntu, Fedora/RHEL, and openSUSE/SUSE systems. It asks before changing system packages and verifies both packages and actual commands/imports afterward. If repository, package-manager, authorization, or distribution support prevents automatic installation, it reports the remaining capabilities and an exact distribution-appropriate command to try manually.

GTK4 overrides are not a stable Libadwaita theming API. Application and GNOME Shell compatibility depends on the upstream theme and GNOME version. Flatpak/Snap applications may use independent themes; this module does not broaden their filesystem permissions. KDE, XFCE, Cinnamon and GDM/login-screen customization are outside this GNOME user-session module.

## Command examples

```bash
rtd-theme-studio list catalog --search orchis
rtd-theme-studio list looks
rtd-theme-studio list os
rtd-theme-studio apply-os mac-dark
rtd-theme-studio list plus
rtd-theme-studio apply-plus falling-leaves
rtd-theme-studio install orchis --profile compact-all-colors
rtd-theme-studio list installed
rtd-theme-studio apply --gtk Orchis-Dark --mode dark
rtd-theme-studio apply --gtk Orchis-Dark --gtk4
rtd-theme-studio apply --gtk Adwaita --gtk4-theme Orchis-Dark
rtd-theme-studio apply --shell ''
rtd-theme-studio apply --wallpaper "$HOME/Pictures/wallpaper.jpg"
rtd-theme-studio apply-look aurora-dark
rtd-theme-studio save-look my-workspace
rtd-theme-studio apply-look my-workspace
rtd-theme-studio undo
rtd-theme-studio reset --ubuntu
rtd-theme-studio reset
rtd-theme-studio uninstall orchis
rtd-theme-studio recover
rtd-theme-studio add-launcher
```

Variant names depend on the chosen profile. Use `list installed` before specifying them. Ubuntu reset requires installed Yaru GTK/icon themes; distribution reset uses the session's schema defaults. Resets affect only supported appearance keys, not all GNOME settings. Undo restores the last appearance snapshot; interrupted transactions must be recovered first.

## Files and recovery

The module respects absolute XDG data/config/state paths **inside the user's home**. With default paths:

| Location | Contents |
| --- | --- |
| `~/.local/share/themes/`, `~/.local/share/icons/` | Managed community assets |
| `~/.local/share/rtd-theme-studio/` | Generated wallpapers, saved looks, source notices and temporary builds |
| `~/.config/gtk-4.0/` | Optional GTK4 CSS import files |
| `~/.config/gtk-3.0/gtk.css` | Marked compact header rules on classic looks only |
| `~/.local/state/rtd-themes/layout.json` | Original dock and panel preferences shared by Studio and Manager |
| `~/.local/state/rtd-theme-studio/installed.json` | Ownership, source commit, download digest, build profile |
| `~/.local/state/rtd-theme-studio/history/` | Appearance and GTK4 snapshots |
| `~/.local/state/rtd-themes/gtk4-original/` | Original GTK4 styles shared by Manager and Studio (existing Studio backups are reused) |
| `~/.local/state/rtd-theme-studio/pending.json` | Interrupted appearance transaction pointer |
| `~/.local/share/applications/rtd-theme-studio.desktop` | Optional app-grid entry |

A snapshot is written before settings change. On an ordinary failure, the backend restores all captured settings and GTK4 files. After interruption, run `recover`; the pending marker prevents further appearance changes until recovery succeeds. Keep the state directory when troubleshooting. Snapshots are retained deliberately; deleting them removes the corresponding recovery ability.

Removal refuses active components and GTK4 references, never overwrites an existing theme directory, and never removes assets outside the managed themes/icons directories. Theme installs use bounded archive extraction, reject traversal and unknown external links, and compile scripts in a network-disabled Bubblewrap sandbox with a private home and read-only system mounts. Package managers/elevation commands are disabled inside the build sandbox. Legitimate internal links are preserved, dangling upstream links are omitted with a notice, and narrowly recorded upstream link corrections are applied before extraction. Upstream licenses/notices are saved with the installed source metadata.

Appearance rollback does not uninstall families downloaded for a look. A hard interruption during asset installation can leave unregistered partial assets; these are never silently overwritten. Inspect and remove such partial directories manually before retrying. Existing backups can refer to themes later removed explicitly; reinstall the family before restoring such a backup.

## Validation

```bash
python3 -m unittest discover -s modules/Theme-Studio/tests -v
bash -n modules/Theme-Studio/rtd-theme-studio
```

Unit tests use temporary homes and simulated settings, covering transactional failures, recovery, concurrent operations, GTK4 preservation, protected removal, path validation, and archive handling. The GTK smoke test requires a display and opens the actual application with a temporary home and the GSettings memory backend; it does not alter desktop appearance. Online catalog/build validation is documented in [Validation](VALIDATION.md).
