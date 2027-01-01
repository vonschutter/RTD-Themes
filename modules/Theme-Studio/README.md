# Theme Studio Plus!

[RTD Themes](../../README.md) · [Desktop screenshots](../../doc/GALLERY.md) · [Sources](REFERENCES.md) · [Validation](VALIDATION.md)

Theme Studio Plus! is the GTK 4 and Libadwaita app for changing your GNOME desktop and terminal. [Install RTD Themes on its own](../../README.md#install-rtd-themes) and search for **Theme Studio Plus!**, or open **RTD → Theme Studio Plus!** with full RTD. Run `rtd-theme-studio` as your desktop user, without sudo. From a checkout, use `./plus-themes.sh --studio` instead.

Use the left sidebar to switch sections. The top-left button hides the sidebar for a larger gallery. In a narrow window it opens over the page and closes when you select a section. Search filters only the current page.

| I want to… | Open |
| --- | --- |
| Apply a coordinated theme, icons and wallpaper | [Looks](#looks) |
| Use a Windows taskbar or a Mac-style dock | [OS Look](#os-look-and-plus) |
| Change colors and wallpaper without rearranging my desktop | [Plus!](#plus-palettes) |
| Set or rotate backgrounds and mix in personal pictures | [Wallpapers](#wallpapers) |
| Apply one component or manage shared families | [Widget Themes, GNOME Shell Themes and Icons](#widget-themes-gnome-shell-themes-and-icons) |
| Change terminal colors, the prompt or fonts | [Terminal](#terminal) |
| Set up a segmented Starship prompt | [Titus Rounded and Titus Sharp](#titus-prompts) |
| Mix installed components or use my own wallpaper | [Customize](#customize) |
| Preview login sounds or set event sounds | [Sounds](#sounds) |
| Save, undo, reset, recover or remove a theme | [Library & Recovery](#library-and-recovery) |

The [palette and brush](Media_files/rtd-theme-studio.svg) identify Studio in both install modes. The application icon is independent of the desktop icon packs you can install and apply. [RTD icon family](https://github.com/vonschutter/RTD-Core-Admin-Tools/blob/main/docs/ICON_DESIGN.md)

## Looks

Choose **Apply Look** for a complete combination. Studio installs missing families, chooses variants for the requested light or dark mode and applies a matching Shell theme where available. Each card illustrates a Files window, dock, wallpaper and color palette and names the GTK and icon families. The card and the installed folder icons use the same artwork. Application and file-type icons still come from the selected family. The illustration shows the three right-hand window controls and the Files palette, not a live copy of your desktop.

**Light and dark mode:** A Look selects an initial mode. Afterward, GNOME’s Appearance switch changes native app surfaces without changing your wallpaper, folders or Shell selection. [See the same Files window in both modes](../../doc/GALLERY.md#files-window-checks). No extension is needed for this toggle. An explicit GTK 4 import in **Themes** or **Customize** can still impose its own palette.

**To switch Looks without closing Files**, enable [Live Theme Updates](#live-theme-updates-in-files) once. Otherwise, finish transfers and select **Restart Files…**. Confirm to close all Files windows and open Home, or quit and reopen Files later. Open applications can keep the previous GTK stylesheet until they restart. Sandboxed applications may not use the system theme. [Compare six actual Files windows](../../doc/GALLERY.md#files-window-checks).

![Looks sidebar and light and dark desktop previews](Media_files/preview.png)

The 30 looks have original 3840 × 2160 SVG wallpapers. Search by name, accent or family. For example, search for **Aurora** to find its two versions. [See Aurora Light applied to GNOME](../../doc/GALLERY.md#a-community-look).

## OS Look and Plus!

**OS Look** changes the desktop layout. **Plus!** changes the colors and artwork on top of it. You can use either page by itself.

**Sound theme** starts checked on both pages. Leave **Match each theme** selected to hear the paired sound scheme. Press ▶ on a card to audition its sign-in sound, or pick another set from the list. Uncheck **Sound theme** to keep your current audio settings. [See the pairings and customize events](#sounds).

![OS Look with Windows and Mac layout choices](Media_files/os-look.png)

| OS Look | Applications and icons | What changes |
| --- | --- | --- |
| Windows 95 Classic | B00merang Windows 95 and [Chicago95](../../doc/ICONS.md) | Compact navy title bars, raised controls, square Files navigation, a matching Apps menu and a bottom taskbar with separate windows. RTD supplies the dark variant. |
| Windows 10 | B00merang Windows 10 and We10X | Flat caption buttons on the right, an outlined address bar in Files and a bottom taskbar with grouped windows. |
| Mac | WhiteSur GTK and icons | Controls on the left, a centered bottom dock and Mojave wallpaper. |

The OS cards show real GNOME desktops, not the wallpaper alone. Select **Apply OS Look** on a light or dark card. Studio checks the extensions for your selection every time you apply it. [Compare all six applied desktops](../../doc/GALLERY.md#os-look).

| Selection | Required GNOME extensions |
| --- | --- |
| Windows 95 Classic or Windows 10 | User Themes, Dash to Panel and Apps Menu |
| Mac | User Themes and Dash to Dock |
| A custom GNOME Shell theme without a layout change | User Themes only |

Studio reuses compatible extensions, repairs missing or damaged user settings schemas when possible, and requests approval to install missing extensions. It enables the required extensions and verifies activation. Switching layouts turns off the competing dock or panel, not unrelated extensions. Standard **Plus!**, wallpaper-only and terminal changes do not require a Shell extension.

Windows looks use a Studio-generated Shell stylesheet alongside the original GTK and icon themes. The Apps button opens GNOME’s categorized menu. Files keeps its GNOME commands and layout; the Classic look styles the toolbar, sidebar, address field and window controls rather than replacing the file manager.

![Classic Light with the Apps menu and taskbar on Debian GNOME](Media_files/classic-menu.png)

### Plus! palettes

**Avengers** uses the existing pack’s artwork and a red accent, folder recoloring and optional window tint. Like other Plus! themes it preserves your layout, light/dark mode and GTK theme. For the original GTK 3 style choose **Customize → Applications / GTK → Avengers** explicitly. Pop and Pop-dark are available there too. GTK 4 applications need not honor GTK 3 styles.

![Plus! with independent checkboxes, desktop previews, folder icons and light/dark swatches](Media_files/plus-gallery.png)

Check any combination of **Icons**, **Window tint**, **Wallpaper**, **Accent**, **Pointer**, **Shell tint** and **Sound theme**, then apply a card. Unchecked parts stay as they are. At least one choice is required. **Undo last change** restores the whole selection in one step.

- **Icons** uses the [bundled Win11 pack](../../doc/ICONS.md#win11-and-plus). Each card shows the folder you’ll get. Studio tints the folder faces, the Files launcher and device accents while keeping the badges, shading and application logos. **Window tint** shows light and dark swatches. The tint follows the surface underneath it without styling the title bar, buttons, text or selections separately.
- **Accent** uses GNOME’s native accent setting when available. **Pointer** uses an installed matching cursor. **Shell tint** is optional: it changes the panel and menu theme through User Themes.
- Click a screenshot to compare **Light**, **Dark** and **Wallpaper**. The [38 desktop screenshots](../../doc/GALLERY.md#plus-98-palettes) show complete examples, not a live simulation of your checkboxes. Only the original wallpaper is ever applied as a background.

| World Traveler · Light | World Traveler · Dark |
| --- | --- |
| [![Light jade desktop with Files](Media_files/plus-previews/world-traveler-light.jpg)](Media_files/plus-previews/world-traveler-light.jpg) | [![Dark jade desktop with Files](Media_files/plus-previews/world-traveler-dark.jpg)](Media_files/plus-previews/world-traveler-dark.jpg) |

**Black wallpaper after a managed update?** At login or desktop refresh, Studio repairs old RTD wallpaper and Start icon paths without reapplying your look. To run that check immediately, use `rtd-theme-studio migrate-launchers` as your desktop user. It also checks personal RTD shortcuts. Saved looks and Undo resolve the moved files when used; the originals stay intact.

**Upgrading an existing Plus! palette?** Check only **Icons** and reapply your card to get tinted Win11 icons without changing the wallpaper, GTK style or window tint. The previous icon set stays available for Undo. Fully quit and reopen Files if icons are cached. No reset is needed.

**Remove Plus! colors** (`rtd-theme-studio clear-plus-colors`) removes the marked GTK layer without changing the rest of your styling. Studio skips linked stylesheets. Apps with custom or sandboxed styles can look different. See the [tint references](REFERENCES.md#plus-98-window-colors).

For the command line, use `rtd-theme-studio apply-plus jazz --tint-only` for burgundy windows, `--tint` for tint and artwork, or no flag for artwork and accent highlights. Add `--tint-shell` to an artwork command for Shell styling. The older `--colors-only` and `--classic-colors` flags still work.

#### Falling Leaves

![Falling Leaves wallpaper with red, orange and gold autumn leaves](../../doc/image/README/plus98/falling-leaves.jpg)

Apply **Mac · Dark**, then apply **Falling Leaves** with Icons, Wallpaper and Window tint checked. The folders turn orange but the dock stays at the bottom. **Undo last change** returns you to Mac Dark. [See the comparison](../../doc/GALLERY.md#keep-the-layout-change-the-colors) or [browse all 19 wallpapers and IDs](../../doc/GALLERY.md#plus-98-palettes).

### Switching full looks

Applying a full Look, OS Look or saved look backs up active GTK 3 and GTK 4 user styles and removes previous overrides before applying the selection. This includes both `gtk.css` and `gtk-dark.css`, along with appearance keys in `settings.ini`. Other preferences, linked source files and bookmarks are left alone. **Library → Undo** restores the previous settings and files in one step.

Community Looks use a translucent tint, not a global GTK 4 theme import. OS Looks add scoped GTK 4 rules for window controls and Files. GTK 3 applications use the selected theme family. Switching to another full look replaces the previous styling and restores any layout preferences no longer needed. Plus! and individual controls remain selective.

**Upgrading from an older version?** Reapply the Look once. Finish transfers and restart Files and any other applications that loaded the old stylesheet at startup. Future GNOME light/dark switches should take effect in running applications that follow the system setting.

Leaving an OS layout restores the dock and panel preferences Studio changed. Mac moves the traffic-light controls to the left and uses a visible bottom dock. Windows uses a full-width bottom panel and right-hand controls. Classic keeps raised buttons and a compact title bar. Other full looks restore right-hand controls. When a full look omits a cursor or accent, the desktop default is used. Your existing app folders and custom names remain in the GNOME overview alongside RTD categories.

Windows 95, Luna, Warp and Solaris use compact GTK 3 and GTK 4 title bars. Extra toolbar controls, subtitles or larger fonts can increase their height. Switching away removes the compact rules. Reopen applications to reload styles.

## Wallpapers

![The Wallpapers page](Media_files/wallpapers.png)

- **Set one picture:** search by subject or category, or select **Browse**, then **Set Wallpaper**. Setting one picture stops rotation for the selected appearance.
- **Rotate a collection:** choose a 1–1,440 minute interval, instant changes or a fade, and **Both modes**, **Light only** or **Dark only**. Select **Start Slideshow** on a category. The fade is included in each interval. **Shuffle** randomizes the order once when applied. **Mojave · Day and Night** switches at 06:00 and 18:00 instead.
- **Mix your own:** tick **Select** on individual pictures across categories. **Get More Wallpapers** adds pictures or a folder to the selection, or opens [Unsplash](https://unsplash.com/wallpapers) to find more. Download any online choices first. Open **My Selection** to review or untick pictures, then start the rotation. The selection is assembled for this session. Keep the original files available.
- **Undo:** use **Library → Undo**. GNOME reads the generated XML under `$XDG_DATA_HOME/rtd-theme-studio/slideshows` (normally `~/.local/share/rtd-theme-studio/slideshows`). No background process, Shell extension or administrator rights are needed for playback.

![Browsing Nature and selecting individual pictures](Media_files/wallpaper-browser.png)

The original 87 RTD wallpapers and Plus! artwork are joined by **846 pictures**: Animals, Gaming, Nature, OS, Roman, SciFi, Ships of the Line, Studio Ghibli, Things, Travel and Ubuntu. The [archive index](../../payload/wallpaper/manifest.json) contains SHA-256 checksums for ten supplied resolutions. The staging copies are optimized JPEGs or PNGs in 7-Zip Ultra packs; each resolution has the same category and picture names.

The installer prefers the primary monitor's physical mode, then XRandR or a connected display's advertised mode, falling back to 1920×1080 without a display. It balances size and aspect ratio, verifies and reuses an existing match or downloads only the needed set, and stages the result to `/opt/rtd/themes/assets/wallpapers/<category>/`. Run the usual update after changing monitors. For a test root, use `RTD_WALLPAPER_SIZE=3440x1440 bash plus-themes.sh --install --root /absolute/test-root`. A full source checkout instead unpacks its selected set on first use into the user cache.

GNOME Settings also lists the new images and 15-minute category slideshows. Browse the category folders through `/usr/share/backgrounds/RTD Collections` or `/usr/share/wallpapers/RTD Collections`. The original collection remains under `/usr/share/backgrounds/RTD`.

```bash
rtd-theme-studio list wallpapers --search forest
rtd-theme-studio slideshow --category 'Ships of the Line' --minutes 30 --fade 5
rtd-theme-studio slideshow --appearance dark --shuffle ~/Pictures/*.jpg
```

## Widget Themes, GNOME Shell Themes and Icons

Choose **Apply** on an installed card. A family can supply several components with the same name. Applying one never automatically selects the others.

| Page | What changes |
| --- | --- |
| [Widget Themes](Media_files/themes.png) | GTK 3 application styling and GTK 4 CSS where supplied. A GTK 3-only theme clears the previous Studio GTK 4 override. Your GNOME light/dark preference, accent, icons, Shell and layout stay as they are. |
| [GNOME Shell Themes](Media_files/shell-themes.png) | The panel, menus and Quick Settings. Select **GNOME default** to clear a custom Shell theme. The taskbar or dock stays in place. Studio releases its own fixed taskbar colors so the new theme can paint the panel. |
| [Icons](Media_files/icons.png) | The desktop icon theme, without changing application or Shell styling. |

| Widget Themes | GNOME Shell Themes |
| --- | --- |
| [![Installed GTK styles](Media_files/themes.png)](Media_files/themes.png) | [![Panel and Quick Settings previews](Media_files/shell-themes.png)](Media_files/shell-themes.png) |

Widget and Shell previews illustrate the installed stylesheet’s colors when available. They do not execute theme code. Extensions, transparency and system accents can affect the result. Icon cards sample actual artwork where available. To mix several components in one step, use **Customize**.

1. Select **Add or Remove** on the relevant page, then search for a family. Widget and Shell pages manage the same family installations. Removing a family removes both kinds of variant, not just the one shown on the current page. Active families are protected.
2. Cards show sample files from the bundled sources. **Standard build** runs the original installer without extra options; prebuilt families include all shipped variants. If multiple builds are supported, choose a profile. Options vary by family and can include compact, all colors, solid and high definition.
3. Select **Install family**. This adds variants to your account **without applying them**.
4. Choose **Back to Installed** to apply a variant. **Remove Family…** is available for Studio-managed families only and asks for confirmation.

![Icon family manager](Media_files/icon-catalog.png)

**[Windows 11 icons](Media_files/win11-family.png):** Search **Icons → Add or Remove Icons** for `win`, `win11` or `Windows 11`. Choose **Shared icon pack** for the base icons or **All Plus! folder colors** for tinted variants, then select **Install family**. Studio reuses the verified Win11 pack instead of downloading another copy. Select the result under **Customize → Icon pack**. Installing a family does not change your current desktop.

All 16 GTK and 16 buildable icon families have [local, checksum-verified source archives](../../doc/SOURCES.md). Studio uses the matching archive before GitHub. Source builds run in a network-isolated Bubblewrap environment. A new build may still need system tools. Cards list the installed profile and variant names. Use **Reinstall family** to repair or switch builds. This replaces managed folders, including edits inside them. If a new profile would remove an active variant, apply another look first. Unmanaged folders are not replaced.

## Sounds

![Sounds page](Media_files/sounds.png)

### Try a sound scheme

1. Choose **Sounds**. The status shows the active set and whether GNOME event and Studio login playback are on. Pick a set to inspect it without changing your desktop.
2. Search by event or filename, or filter by session, windows, alerts, controls, devices or edits. Use ▶ to preview individual clips. A system fallback means the set has no specific clip for that event.
3. Use the folder button on a row to choose a WAV or Ogg Vorbis clip (up to 16 MiB). The undo arrow resets just that assignment. **Custom folder** also recognizes standard event filenames such as `desktop-login.ogg`, `dialog-error.wav` and `device-added.oga`, and older names such as `Windows XP Error.wav`. It starts at `~/bin/LegacyCustomSounds`. Enter a path and press Enter or use **Choose folder**.
4. Choose **Play on login**, **Keep login setting** or **Remove login sound**, then **Apply sound theme**. The login player resolves the active clip at sign-in. A recognized older RTD startup action is suspended so it cannot play a second sound; Undo restores it. Unrecognized personal login files are protected.

**System defaults** clears Studio’s active sound associations and login action. **Undo last change** restores the last combined desktop and sound snapshot. A full look without a sound pairing returns an active RTD scheme to system defaults. Partial changes, **Window tint only** and an unchecked sound option preserve your current audio.

### Plus! pairings

These are RTD pairings by subject, not a reconstruction of the original retail combinations. All 18 sets are selectable separately. Where a set lacks a clip, Studio uses a related sound from the same set. The complete scheme replaces the previous association in one switch, never by merging it with the old files.

| Plus! theme | Sound scheme |
| --- | --- |
| Architecture | Leonardo Da Vinci |
| Avengers | Robotz |
| Cathy | Utopia |
| Cityscape | The Golden Era |
| Corbis Photography | Underwater |
| Doonesbury | Sports |
| Falling Leaves | Nature |
| Fashion | The Golden Era |
| FoxTrot | Dangerous Creatures |
| Garfield | Jungle |
| Geometry | Science |
| Horror Channel | Mystery |
| Jazz | Musica |
| Peanuts | Baseball |
| PhotoDisc | Inside Your Computer |
| Rock ’n’ Roll | The 60's USA |
| Science Fiction | Space |
| Windows 98 | Windows 98 |
| World Traveler | Travel |

### OS Look pairings

Light and dark modes share the same audio. **Windows 95 Classic** uses The Microsoft Sound and Windows NT logoff. **Windows 10** uses the supplied Windows logon and logoff clips. Both use the Windows 98 set for other events. **Mac** uses Utopia as a stylistic match; no original Mac sound set was supplied. Choose another scheme from the menu if preferred.

Studio enables GNOME event sounds and input feedback. The 70 event IDs cover sign-in/out, window actions, menus, alerts, buttons, trash, messages and devices. Applications and the desktop decide which events to emit. For example, not every toolkit plays window sounds or sends a sign-out event. Studio does not raise volume, unmute the device or install a background event monitor.

### From the terminal

```bash
rtd-theme-studio list sounds
rtd-theme-studio preview-sound mystery --event menu-popup
rtd-theme-studio apply-plus falling-leaves --tint
rtd-theme-studio apply-plus jazz --no-sounds
rtd-theme-studio apply-os win10-light --sounds robotz
rtd-theme-studio apply-sounds nature --login
rtd-theme-studio apply-sounds classic --clip dialog-error "$HOME/bin/LegacyCustomSounds/DS9 ERROR.WAV"
rtd-theme-studio apply-sounds local --directory "$HOME/bin/LegacyCustomSounds"
rtd-theme-studio reset-sounds
rtd-theme-studio undo
```

On **Plus!** and **OS Look**, `--sounds ID` overrides the pairing and `--no-sounds` preserves the current scheme. For `apply-sounds`, omitting `--login` or `--no-login` preserves the existing login setting.

### Where sounds are stored

Both standalone installation and RTD Setup verify and unpack the [296-clip archive](../../payload/sound/Plus!-Sound-Themes.zip) to `/opt/rtd/themes/assets/sounds` during staging. A direct source checkout uses its private XDG cache. No extra download is needed. The account’s named freedesktop sound themes live under `~/.local/share/sounds`; only one is selected at a time. Previous sets remain available for Undo. The per-user login action lives at `~/.config/autostart/rtd-studio-sound.desktop`. Custom XDG locations are honored.

## Terminal

[Compare live prompts](../../doc/GALLERY.md#titus-prompts) · [Install fonts](#fonts) · [Troubleshooting](#terminal-troubleshooting)

![Terminal page with prompt, font and color controls](Media_files/terminal.png)

1. Select the terminal. **Ptyxis**, **GNOME Terminal** and **Tilix** use their default profile. Ptyxis shares the font across profiles. For other terminals, choose **Other terminal · shell colors (OSC)**. The emulator must support OSC 4/10/11/12; set its font in the emulator itself.
2. Select **Bash** or **Zsh**, then choose the **Prompt** before editing colors or fonts. The [Titus prompts](#titus-prompts) set both controls when selected. **Starship · Developer** shows user, host, directory and Git status. **Starship · Compact** shows the path and a prompt symbol. **Classic user@host** and **Minimal path** work without Starship.
3. Keep the suggested colors or [pick a palette](../../doc/GALLERY.md#terminal-palettes). Select a swatch to change the background, text, cursor or any of the 16 ANSI colors. **Reset colors** reloads the chosen palette in the preview.
4. Pick a font and size. Set any component you don’t want to change to **Keep current**. Click **Apply terminal theme**, review any installation prompts, then open a **new terminal window**.

The prompt applies to new interactive sessions of the selected shell, even in other terminals. Studio uses marked sections in `.bashrc` or `.zshrc` and its own Starship configuration. It does not replace your existing Starship configuration or write through linked startup files. Switching from portable colors to a native palette removes Studio’s portable color section for that shell.

**Remove Studio prompt** removes the managed prompt when you apply. **Undo terminal change** restores the previous terminal settings or recovers an interrupted terminal update. It preserves edits outside the marked sections and does not consume your desktop Undo. Installed fonts, Starship and generated palettes remain available.

**OEM Tweaks → Terminal** uses this same engine for the **RTD prompt and terminal theme** switch. To use the preset directly, run `rtd-theme-studio oem-terminal on` as your normal user. It chooses the detected terminal and Bash or Zsh, GNOME Dark, Titus Rounded and (for native profiles) DroidSansM Nerd Font 10. Run `rtd-theme-studio oem-terminal status` to check without requesting installation, or `rtd-theme-studio oem-terminal off` to restore the previous settings. The switch only undoes its own unchanged preset, not a later manual adjustment or a new Studio theme. The separate message-of-the-day switch belongs to Core and does not require Studio.

### Titus prompts

**Starship · Titus Rounded** uses [RTD’s Chris Titus-inspired configuration](titus.toml). **Starship · Titus Sharp** changes only the two ends of the bar. [Compare both in a running Bash session](../../doc/GALLERY.md#titus-prompts).

| What you want | After choosing the prompt |
| --- | --- |
| Match the screenshot | Keep **GNOME Dark**, **DroidSansM Nerd Font** and **10 pt**. Studio offers to install the matching regular face from RTD’s local archive if needed. |
| Change only the prompt | Set **Colors** and **Font** to **Keep current**. Your terminal needs a Nerd Font to draw the separators and icons. |
| Use portable shell colors | Studio offers the bundled font if it finds no Nerd Font. Select the font in your terminal’s own preferences. |

**From the command line**, specify the palette and font explicitly to match the screenshot. This example uses Ptyxis and Bash:

```bash
rtd-theme-studio apply-terminal --target ptyxis --shell bash \
  --prompt titus-rounded --palette gnome-dark --font droid-regular --size 10
```

To switch to pointed ends without changing your current colors or font:

```bash
rtd-theme-studio apply-terminal --shell bash --prompt titus-sharp
```

Replace `bash` with `zsh` if needed. Open a new shell after each change. To reverse the most recent terminal change, run `rtd-theme-studio undo-terminal` and open a new shell again.

### Terminal troubleshooting

| What you see | What to check |
| --- | --- |
| No Titus choices | Close Studio and [update your installation](../../README.md#getting-started). Run `rtd-theme-studio list terminal --search titus`. Look for `titus-rounded` and `titus-sharp` before reopening Studio. |
| Boxes instead of arrows or icons | Select a Nerd Font in the active terminal profile and reopen the terminal. To match the screenshot, install and select **DroidSansM Nerd Font** (`droid-regular`). The similarly named **DroidSansM Nerd Font Mono** (`droid`) scales the symbols differently. |
| Only the username, path and time | This is normal at home. Enter a Git repository to see its branch. Status symbols appear when there are changes. Language versions and Docker context depend on the project and available tools. |
| The old prompt is still visible | In a new terminal run `ps -p $$ -o comm=` to check which shell is running. Apply the prompt to that shell. For Starship, `printenv STARSHIP_CONFIG` should show Studio’s managed TOML file. |

### Fonts

Use **Install fonts → Install…** to add fonts without changing your terminal. Fontconfig checks what is already installed. You can also choose a catalog font while applying a theme and approve installation if needed.

| Source | Choices |
| --- | --- |
| [Local Nerd Fonts archive](../../payload/font/oem-nerd-fonts-selection.7z) | FiraCode, Hack, JetBrainsMono, SauceCodePro, DroidSansM, LiterationMono, NotoMono, NotoSansM, OpenDyslexicM and UbuntuMono. Choose one Mono family or all ten (about 222 MiB installed). The regular DroidSansM Nerd Font face for the Titus prompts is available separately from the same archive. |
| [Online, per user](terminal_fonts.json) | Microsoft Cascadia Code and Cascadia Mono, plus MesloLGS, CaskaydiaCove and Iosevka Nerd Font Mono. Studio verifies the downloads, keeps license files and checks that Fontconfig sees the family. |
| Microsoft Core Fonts, system-wide | Optional Debian/Ubuntu package including Courier New, Arial and Times New Roman. Requires contrib or multiverse, Internet access and sudo. Review any license prompt yourself in the terminal. |

Studio reuses a working Starship installation. Otherwise it offers an account-only copy of the bundled x86-64 executable or a verified release on supported architectures.

> `rtd-theme-studio --terminal` opens the interactive text menu. From a checkout, use `./plus-themes.sh --studio --terminal`. The top-level `./plus-themes.sh --terminal` installs shared Nerd Fonts and Starship. As a normal user it then applies a reversible Bash prompt through Studio. As root it leaves individual accounts and the skeleton untouched.

## Customize

![Customize with independent theme, icon and wallpaper choices](Media_files/customize.png)

Choose an application theme, Shell theme, icon set, cursor, appearance or accent. Use **Browse…** for your own wallpaper. **Keep current** leaves that component alone. Choose **GNOME default** to clear a custom Shell theme. Select **Apply selected elements** when ready. If another tool installed a theme while Studio was open, use **Refresh installed variants**.

The GTK 4 checkbox applies available CSS. With it checked, switching to a GTK 3-only theme clears the previous RTD GTK 4 override. Uncheck it to leave GTK 4 styling untouched. On the command line, `--gtk4` requires compatible CSS, `--no-gtk4` leaves it alone and `--gtk4-theme` selects a different GTK 4 variant.

## Library and recovery

Library follows GNOME’s [boxed list guidance](https://developer.gnome.org/hig/patterns/containers/boxed-lists.html): related controls are grouped with short descriptions, and reset actions are separate from regular use.

![Library with grouped actions](Media_files/library.png)

Open **Library** and enter a name such as `workday`. Use lowercase letters, numbers and hyphens, starting with a letter or number, up to 64 characters. Select **Save**. Replacing an existing look asks for confirmation. To reuse it, select the saved name and click **Apply**.

A saved look records the appearance components, local wallpaper path, mode, accent, recognized GTK 4 theme and managed family profiles. It is not a backup of the entire desktop, extensions or terminal. Keep personal wallpapers in place. Studio reinstalls missing managed families when applying the saved look.

| What happened? | What to use |
| --- | --- |
| You want the previous Studio desktop back | **Last Appearance Change → Undo** or **Undo last change** on OS Look or Plus!. This is one step, not a history browser. |
| Studio stopped during a desktop change | **Recover interrupted change** before applying anything else. Keep the state directory until recovery succeeds. |
| You want a clean starting point | **Reset to distribution defaults** or **Reset to Ubuntu defaults (Yaru)**. The Ubuntu option needs installed Yaru GTK and icon themes. |
| You want to remove a downloaded family | Switch away from it first, then **Remove a Family → Remove…**. Studio refuses to remove active or unmanaged themes. |
| The top bar loses its style after unlocking | [Check the saved theme and enable optional recovery](#shell-theme-after-unlock). |
| You started from a checkout | **Add Shortcut** creates a personal launcher. Keep the checkout in place so the launcher still works. |

**Reset is different from Undo.** Both reset buttons and `rtd-theme-studio reset` set aside personal `gtk.css` and `gtk-dark.css` files for GTK 3 and 4, including styles saved before Studio was installed. They clear theme, icon, cursor, dark-mode and window-button overrides in the GTK settings files without removing bookmarks or unrelated preferences. Older saved styles are archived with the reset snapshot so they cannot return when switching looks. **Last Appearance Change → Undo** restores the pre-reset files and settings.

**If Files still shows the previous style**, finish any file transfers, then select **Also quit Files** in the reset dialog. Reopen Files after reset. Closing just a window may leave Nautilus running with the old stylesheet. From a terminal, use `nautilus --quit` after reset. Restart any other affected applications too.

For terminal changes, use **Undo terminal change** on the Terminal tab. Desktop and terminal Undo leave installed assets in place.

### Live theme updates in Files

Open **Library → GNOME Files → Live Theme Updates → Enable…**. This optional extension is for native Nautilus 43 and later. Studio checks for [nautilus-python](https://gnome.pages.gitlab.gnome.org/nautilus-python/) and offers to install the loader if missing (`python3-nautilus` on Debian and Ubuntu). Only the package installation needs administrator authorization.

If Files is running, finish transfers and **quit and reopen it once** to load the extension. Closing a window may leave Files running. After that, applying a Studio stylesheet or using Undo refreshes open Files windows in place. GNOME itself handles changes to the light/dark setting and native accents. The optional extension refreshes the tint and decorations when Studio changes them. The extension watches Studio’s transaction markers and GNOME preferences, not your personal documents. It never stops a process.

```bash
rtd-theme-studio live-files status  # reports the per-account registration
rtd-theme-studio live-files on
rtd-theme-studio live-files off
```

**Disable…** removes only Studio’s extension link from `~/.local/share/nautilus-python/extensions`. Quit Files once to unload it. If running Studio from a checkout, keep it in place while enabled.

GTK loads a user stylesheet when the application starts. When removing a theme or resetting to system defaults, a style loaded at startup may remain beneath the live layer until the next restart. Other apps and sandboxed copies of Files do not load this extension and may still need to restart.

### Shell theme after unlock

GNOME uses its own style while locked. If the desktop panel stays black after unlocking, run `rtd-theme-studio shell-status` **in the affected desktop session**, before reapplying a look. This is a read-only check.

- **`selected`** is the saved Shell theme, separate from the application theme. An empty string means GNOME default. If a custom name has no **`expected_stylesheet`**, select an installed variant in **Customize → GNOME Shell**.
- **`conflicting_extensions`** lists enabled extensions known to override User Themes. **Accent user theme** can rewrite the saved name based on the accent and light/dark mode. **User Style** loads its own stylesheet and can restore the default panel even when the saved name is correct.
- **`shadowed_stylesheets`** lists other files with the same theme name. User Themes searches `~/.themes` before the user and system data directories. Two installed copies of the extension do not mean both run: check **`loaded_extension`**, **`active`** and **`extension_error`**.
- **`recent_theme_loads`**, when available, shows recent loading messages from GNOME Shell. The expected file is a lookup result, not a measurement of the displayed panel.

If Studio reports a conflict, select the desired theme in **GNOME Shell Themes** and click **Apply** or **Reapply**, or run `rtd-theme-studio apply --shell Orchis-Dark` for the installed Orchis Dark variant. Choose **Disable and apply** to turn off just the listed extensions before applying the theme. They stay installed. **Last Appearance Change → Undo** restores their previous state. Cancel to leave the choice with those extensions instead.

If the selection and file are correct, there are no conflicts and the panel still reverts, choose **Library → Enable Shell theme recovery after unlock…** or run `rtd-theme-studio enable-shell-recovery`. Review the prompt and sign out and back in once if GNOME has not discovered the new extension.

The optional **RTD Shell Theme Recovery** extension for GNOME 45–50 checks once, 1.5 seconds after returning to the desktop. It reloads a mismatched stylesheet only when User Themes is active and its current selection points to a file. It does not store a second theme, change the lock screen or run a background service. Disable it in GNOME Extensions or use **Last Appearance Change → Undo** immediately after enabling it.

## Install-time preparation

The [Themes installer](../../modules/installer/install.py) prepares Studio's software and the three supported GNOME layout extensions before first use. The standalone terminal asks before adding missing prerequisites. A live GNOME install checks User Themes, Dash to Panel and Dash to Dock against the local Shell version and settings schemas. Missing extensions use native packages first, then matching GNOME Extensions releases. RTD's fallback copies live under `/usr/local/share/gnome-shell/extensions`. They are not enabled automatically. Current layout, wallpaper and personal extension directories are untouched.

1. Reopen **Settings → Appearance**. The bundled backgrounds are registered in the GNOME gallery. You can also browse `/usr/share/backgrounds/RTD`.
2. Sign out and back in if newly installed extensions are not yet listed. Do not enable both layout extensions at once.
3. To retry system prerequisites, run `rtd-theme-studio --setup-dependencies`. If a matching release is not available, Studio also retries for your own account on **Apply**. The optional unlock-recovery extension, user-selected terminal, Nerd Fonts and shell prompts remain opt-in.
4. To check without changing anything, run `python3 -I -B "$(dirname "$(readlink -f "$(command -v rtd-theme-studio)")")/install_support.py" --check`.

[Illustrated GNOME checks](https://github.com/vonschutter/RTD-Setup/blob/main/docs/GETTING_STARTED.md#verify-theme-studio-after-installation)

## Requirements and troubleshooting

If Studio cannot start, the launcher shows a desktop error with the next step. For automation, prefix a command with `--auto` or `--noninteractive`, for example `rtd-theme-studio --noninteractive list installed`. With no command these flags prepare the GUI runtime without opening a window. System repairs require existing noninteractive sudo authorization. Microsoft Core Fonts still requires interactive license review.

- **Runtime:** GNOME on Linux, Python 3.10+ and PyGObject with Gio/GLib. The graphical interface also needs GTK 4, Libadwaita and a display. Run in your desktop session without sudo.
- **Missing prerequisites:** Review the named packages and select **Install and continue** to resume the same selection. Only system package installation needs administrator authorization. If you cancel, you can retry the selection later.
- **Source builds:** Bubblewrap needs unprivileged namespaces. GTK source themes may need Sass, Murrine or GNOME extra themes. WhiteSur also needs `glib-compile-resources` and `xmllint`. On Fedora/RHEL the resource compiler comes from `glib2-devel`.
- **Shell and layout:** If GNOME’s live installer is unavailable, Studio can download a compatible per-user copy and continue with the same selection. **Extension activation pending** means the settings are saved but Studio could not verify activation. Unlock the desktop or, for a newly installed or updated extension, sign out and back in once. If GNOME rejects activation or reports an extension error, Studio rolls back the appearance change. Check GNOME Extensions for the named extension before retrying.
- **Colors and borders:** Native accents require GNOME 47+. Older systems can still use Plus! highlights in compatible GTK 4 apps. Flatpaks, Snaps and apps with their own decorations may look different. Studio does not broaden sandbox permissions.
- **Archive mismatch:** Restore the matching archive or repair the RTD installation. Studio rejects a bad checksum rather than running unverified content.

## Command examples

Use `rtd-theme-studio --help` for the installed commands. In a checkout, replace `rtd-theme-studio` with `./plus-themes.sh --studio`. The list commands return JSON.

```bash
rtd-theme-studio list looks
rtd-theme-studio list os
rtd-theme-studio list plus --search leaves
rtd-theme-studio list catalog --search orchis
rtd-theme-studio list installed
rtd-theme-studio list managed
rtd-theme-studio list terminal
rtd-theme-studio list fonts
```

**Apply a layout, add a palette and undo the palette:**

```bash
rtd-theme-studio apply-os mac-dark
rtd-theme-studio apply-plus falling-leaves
rtd-theme-studio undo
```

**Install a family and use a variant.** Check `list installed` for the exact names your build produced.

```bash
rtd-theme-studio install orchis
rtd-theme-studio apply --gtk Orchis-Light --mode light
rtd-theme-studio save-look workday
rtd-theme-studio apply-look workday
```

**Set up the terminal independently:**

```bash
rtd-theme-studio install-font jetbrains
rtd-theme-studio apply-terminal --palette violet --shell bash --prompt starship --font jetbrains --size 12
rtd-theme-studio undo-terminal
```

For all ten bundled families use `rtd-theme-studio install-font bundled`. For an interrupted desktop operation use `rtd-theme-studio recover`; for a distribution reset use `rtd-theme-studio reset`.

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

Studio checks archive paths and links, builds with networking disabled and keeps rollback snapshots. A failed appearance change triggers rollback. Undo can refer to an asset you later removed; reinstall the family before retrying.

[Validation and test commands](VALIDATION.md) · [Upstream projects and asset provenance](REFERENCES.md)
