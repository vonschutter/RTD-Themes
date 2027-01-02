# Theme Studio Plus! illustrated guide

[Install or update](../README.md#install-rtd-themes) · [Compare desktops](GALLERY.md) · [Troubleshooting](#troubleshooting) · [Command reference](COMMANDS.md)

**What do you want to keep?** If you like your current layout, use **Plus!** or change a single component. If you want the taskbar, dock and window controls to move, use **OS Look**. The steps in each section below work independently.

| I want to… | Open |
| --- | --- |
| Try a coordinated desktop | [Looks](#looks) |
| Use a Windows-style taskbar or Mac-style dock | [OS Look](#os-look-and-plus) |
| Change selected colors, folders, artwork or sounds | [Plus!](#plus-palettes) |
| Set a picture, rotate a collection or use my photos | [Wallpapers](#wallpapers) |
| Change buttons, headers and other application controls | [Widget Themes](#widget-themes) |
| Change the panel, menus and Quick Settings | [GNOME Shell Themes](#gnome-shell-themes) |
| Change folders and app icons | [Icons](#icons) |
| Set up a prompt, pick colors or install fonts | [Terminal](#terminal) |
| Preview alerts and customize sign-in sounds | [Sounds](#sounds) |
| Mix components without choosing a preset | [Customize](#customize) |
| Save a look, undo, recover, reset or enable live updates | [Library](#library-and-recovery) |

## First steps

The Studio window screenshots show GNOME on Debian. Available styles and terminals vary by system. A wider window fits more cards in a row.

1. Press **Super** (often the Windows key), type `Theme Studio` and select the palette-and-brush icon. You can also run `rtd-theme-studio` as your normal desktop user. If it’s missing, [install RTD Themes](../README.md#install-rtd-themes).
2. Pick a page in the left sidebar. The top-left button hides or reveals the sidebar. On narrow windows, select a page to close the overlay. Where available, search filters the current page. Clear the search to see everything again.
3. For a small first change, open **Wallpapers**, search for `Yosemite` and click **Set Wallpaper** under one picture. Wait for the message at the bottom of Studio.
4. To reverse it, open **Library → Last Appearance Change → Undo**. Do this before applying another desktop change.

[![GNOME overview search for Theme Studio Plus, with the palette-and-brush launcher centered below the search field](image/guide/gnome-search.png)](image/guide/gnome-search.png)

**Before trying several changes:** [Save your current combination](#save-and-reuse-a-look) if you want to use it later. Desktop Undo remembers **one** change, including wallpaper and sound changes. Terminal changes have a separate Undo. Neither removes installed assets.

## Looks

1. Open **Looks**. Search by name, accent or family. Try `Aurora` to compare the light and dark cards.
2. Check the names under the preview. The first is the application theme family and the second supplies the base icons. The preview illustrates the palette; it does not predict your current panel layout.
3. Click **Apply Look**. Review any requests for missing tools or extensions. Studio installs missing families and applies the matching style, folders, wallpaper and, where available, Shell theme.
4. Open **Files** to check the result. If it retains an older style, [refresh Files](#live-theme-updates-in-files). To reverse the change, use **Library → Last Appearance Change → Undo**.

| Choose a card | See the result |
| --- | --- |
| [![Looks page with Aurora Light and Aurora Dark, the theme and icon family names, and Apply Look buttons](image/guide/preview.png)](image/guide/preview.png) | [![Aurora Light applied: blue folders, a pale blue Files window and a floating top panel](image/README/aurora-light.jpg)](image/README/aurora-light.jpg) |

A full Look replaces prior styling. Leaving an OS Look also restores the previous panel or dock preferences and moves window controls back to the right. A Look without a sound pairing returns an active Studio sound scheme to system defaults. To keep your current layout and sounds, [apply selected parts instead](#plus-palettes).

## OS Look and Plus!

### Change the layout with OS Look

1. Open **OS Look** and choose a light or dark version. The six cards show real GNOME desktops. [Compare them at full size](GALLERY.md#os-look).
2. **Sound theme** starts checked. Press ▶ on a card to hear the sign-in clip. Leave **Match each theme** selected, choose a different scheme for all cards, or uncheck **Sound theme** to preserve your existing audio.
3. Click **Apply OS Look** on your chosen card. Review any extension requests. Let Studio switch the taskbar or dock; don’t enable both yourself.
4. Check the placement of the window controls and open the menu or dock. To return to the previous desktop, select **Undo last change**.

![OS Look showing Windows 95 Classic Light and Windows 10 Light with the sound selector, preview buttons and Apply OS Look actions](image/guide/os-look.png)

| Layout | What to expect |
| --- | --- |
| Windows 95 Classic | Navy title bars, raised buttons on the right, [Chicago95 icons](ICONS.md), a categorized Apps menu and a bottom taskbar with separate window titles. |
| Windows 10 | Flat controls on the right, an outlined address bar in Files and grouped apps on the bottom taskbar. |
| Mac | Red, yellow and green controls on the left, WhiteSur icons, a centered dock and Mojave wallpaper. |

![Windows 95 Classic Light applied on Debian: the Apps menu and taskbar have dark labels on silver, and Files has a blue title bar and yellow folders](image/guide/classic-menu.png)

*These are GNOME layouts. Files still uses GNOME’s commands and navigation. The Apps menu is a GNOME extension, not a Windows Start menu.*

### Plus! palettes

1. Open **Plus!**. Click the **picture** on a card to inspect **Light**, **Dark** or **Wallpaper**. Close the preview to return. This only changes the preview; it does not switch your desktop mode.
2. Check the parts you want. Unchecked parts stay as they are. At least one box must be checked.
3. If **Sound theme** is checked, use ▶ to preview the pairing or choose another scheme. [See the pairings](#plus-pairings).
4. Click **Apply selected**. With only one box checked, the button names that action instead, for example **Apply window tint**.
5. Use **Undo last change** to reverse the whole selection, or **Remove Plus! colors** to remove only Studio’s window color layer. The latter does not undo wallpaper, icons, native accent or Shell changes.

![Plus! showing the seven checkboxes above Architecture, Avengers and Cathy; each card includes folder and tint samples and an Apply selected button](image/guide/plus-gallery.png)

| Option | What changes |
| --- | --- |
| Icons | Tinted Win11 folder and file-manager artwork. The underlying icon family still supplies application logos. |
| Window tint | A subtle wash over compatible windows and content. It follows light and dark surfaces. |
| Wallpaper | The original background image, never the desktop screenshot. |
| Accent | GNOME’s highlight color on supported desktops. |
| Pointer | A matching installed cursor when available. |
| Shell tint | Panel and menu colors through User Themes. Leave this off to keep your current Shell style. |
| Sound theme | Desktop events and sign-in playback. Leave this off to keep your current sounds. |

#### Falling Leaves

To recreate the [landing page](../README.md), start with **OS Look → Mac · Dark**. Skip this step if you want to keep your current layout.

1. In **Plus!**, search for `orange` and locate **Falling Leaves**.
2. Check only **Icons**, **Window tint** and **Wallpaper**.
3. Click **Apply selected**. The folders turn orange and the wallpaper changes. The dock, control positions and sound settings stay put.

| Preview before applying | Apply just three parts |
| --- | --- |
| [![Falling Leaves full look preview with Dark selected in the top menu](image/guide/falling-preview.png)](image/guide/falling-preview.png) | [![Orange search results with Icons, Window tint and Wallpaper checked; an applied message and Restart Files button appear below](image/guide/falling-leaves-applied.png)](image/guide/falling-leaves-applied.png) |

[Compare before and after](GALLERY.md#keep-the-layout-change-the-colors) · [Browse all 19 palettes](GALLERY.md#plus-98-palettes)

### Switching full looks

There is no need to reset manually between full looks. Studio backs up the active styles, sets aside the previous overrides and applies the new combination as a single change. Your personal app folders and the RTD overview categories remain. **Undo** restores the previous appearance, not an intermediate reset.

A Look selects an initial light or dark preference. You can switch it later in **GNOME Settings → Appearance**. An explicitly applied widget theme may impose its own palette, and some apps draw their own controls. [Compare the same Files window in both modes](GALLERY.md#files-window-checks).

[↑ All tasks](#theme-studio-plus-illustrated-guide) · [Next: Wallpapers](#wallpapers)

## Wallpapers

**Use your wallpapers offline.** Installation includes the 87 RTD backgrounds and all 846 pictures in 11 categories. Before travelling, finish installation while connected. No separate category downloads are needed.

**Changed displays?** Choose the picture or slideshow again in Studio. It checks the primary screen each time you apply a selection. On a different screen, it creates a local version from the original without stretching it or changing your own pictures. A soft background preserves the entire scene when filling the display would crop too much. A large slideshow may take a little time the first time you fit it to another display. Return to your usual screen and reapply to reuse the existing version. Simply connecting a monitor does not change your desktop settings.

### Set one picture

1. Open **Wallpapers**. Choose **Both modes**, **Light only** or **Dark only**. If you pick a mode you aren’t currently using, the result appears when you switch to it.
2. Search across collections, or click **Browse** on a category to search just that collection. Use the page arrows for more results and the back arrow to return to collections.
3. Click **Set Wallpaper** beneath a picture. That stops any slideshow for the chosen mode. **Select** only adds a picture to a list.

![Wallpaper collections with Browse and Start Slideshow under each cover; interval, fade, shuffle and appearance controls are above the grid](image/guide/wallpapers.png)

### Rotate a collection

1. Set **Change every** to a value from 1 to 1,440 minutes. Choose **Instant** or a fade. The fade is included in the interval.
2. Check **Shuffle** for a randomized order. The order is shuffled once when you apply it.
3. Click **Start Slideshow** on the collection card or inside the collection. You can close Studio; GNOME continues playback.

**Search does not shorten a collection slideshow.** If the search shows only two Yosemite pictures in Nature, **Start Slideshow** still rotates all of Nature. Use **My Selection** to rotate just those two.

### Mix collections and personal photos

1. Browse **Nature**, search for `Yosemite`, then tick **Select** under the pictures you want. Use the back arrow and add a picture from **Travel**, such as **Amsterdam Canal**.
2. To include your own files, choose **Get More Wallpapers → Choose Pictures…** or **Add a Folder…**. Folder import reads pictures directly in the chosen folder. **Find Wallpapers Online ↗** opens a website; download the files first, then choose them in Studio.
3. Open **My Selection**. The number in parentheses is the picture count. Untick a picture to remove it. With one picture, the action is **Set Wallpaper**; with two or more it is **Start Slideshow**.
4. Choose the interval and mode, then apply. The selection list lasts for this Studio session, but the applied slideshow continues after you close it. Keep the original files in place.

| Select across categories | Review before applying |
| --- | --- |
| [![Nature filtered to Yosemite Blue and Yosemite Stillness, both checked, with My Selection showing two](image/guide/wallpaper-browser.png)](image/guide/wallpaper-browser.png) | [![My Selection with two Yosemite pictures and Amsterdam Canal, a 30-minute interval, five-second fade and Shuffle checked](image/guide/my-selection.png)](image/guide/my-selection.png) |

![Get More Wallpapers menu showing Choose Pictures, Add a Folder and Find Wallpapers Online](image/guide/wallpaper-import-menu.png)

### Mojave day and night

1. Find **Mojave · Day and Night**. Select **Day and Night** on its card, or **Browse → Use Day and Night**.
2. The day picture starts at 06:00 and the night picture at 18:00. The timer, fade and shuffle controls are unavailable for this schedule.
3. To stop the schedule, click **Set Wallpaper** under either image, or use **Library → Undo** immediately after starting it.

[![Mojave Day and Night with the two desert pictures, fixed schedule and Use Day and Night button](image/guide/mojave-day-night.png)](image/guide/mojave-day-night.png)

[↑ All tasks](#theme-studio-plus-illustrated-guide) · [Next: Widget Themes, GNOME Shell Themes and Icons](#widget-themes-gnome-shell-themes-and-icons)

## Widget Themes, GNOME Shell Themes and Icons

These pages open on installed choices. **Apply** changes one component. Installing a family and applying a variant are separate actions, even when two pages show the same name.

### Widget Themes

1. Open **Widget Themes** and search for a window style. Each card lists the GTK versions it supplies.
2. Click **Apply** or **Reapply**. This changes GTK 3 widgets and available GTK 4 styling, not the panel, icons, layout or GNOME light/dark preference.
3. Reopen an application if it still shows the previous style. A GTK 3-only theme clears Studio’s previous GTK 4 override. Use [Customize](#customize) if you want to leave GTK 4 untouched.

![Widget Themes showing separate Adwaita and Adwaita-dark window illustrations, GTK support labels and the Add or Remove Widget Themes button](image/guide/themes.png)

### GNOME Shell Themes

1. Open **GNOME Shell Themes**. Compare the panel, clock, menus and Quick Settings in the thumbnails. They illustrate colors and shapes from the installed styles; extensions and transparency can affect the final result.
2. Select **Floating top panel** for inset, rounded edges or **Transparent top panel** to show the wallpaper through the bar. You can combine them. Click **Apply** or **Reapply** on a variant, including GNOME default. Approve User Themes if needed. Studio keeps the layout and application style, and releases panel colors it previously set so the new theme can take effect.
3. Open Quick Settings to check the result. To remove the panel overrides, turn both switches off and reapply the original card. Undo restores the previous selection; Studio does not edit the installed stylesheet. Use **Reapply** to reload a selected style, or **GNOME default → Apply** to clear the custom Shell theme. If it changes after locking, see [unlock recovery](#shell-theme-after-unlock).

![GNOME Shell Themes with GNOME default in use and an Arc preview showing a light Quick Settings menu under a dark panel](image/guide/shell-themes.png)

### Icons

1. Open **Icons** and compare the folder samples. Search for `Chicago95` to find the classic yellow folders.
2. Click **Apply**. The button changes to **In Use**. This does not select a matching widget or Shell theme.
3. Open Files to see the result. If an app caches old icons, quit and reopen it after transfers finish.

![Installed icon themes showing Adwaita in use alongside Arc, Chicago95 and Flatery variants](image/guide/icons.png)

### Install, replace or remove a family

A **family** is a collection such as Orchis. A **variant** is an installed choice such as Orchis-Dark.

1. On the relevant page, click **Add or Remove Widget Themes**, **Add or Remove GNOME Shell Themes** or **Add or Remove Icons**.
2. Search for the family. Choose **Standard build** or one of its offered profiles, such as compact, solid or all colors. Some families come with all variants and have no profile choice.
3. Click **Install family** and review any requests for missing tools. Installation adds choices to your account without applying them.
4. Click **Back to Installed** and apply a variant. If the family supplies both widgets and Shell styles, apply each on its own page.
5. To switch build profiles, use **Reinstall family**. It replaces managed folders, including local edits. To remove the whole family, change away from any active variants, select **Remove Family…** and confirm. Widget and Shell pages share the same family installation. Studio won’t remove an active family or one it didn’t install.

| Before installation | After installation |
| --- | --- |
| [![Orchis in the Shell catalog with the Standard build selector and Install family button](image/guide/shell-catalog.png)](image/guide/shell-catalog.png) | [![An already installed Dracula family in the widget catalog with Reinstall family and Remove Family actions](image/guide/widget-family-installed.png)](image/guide/widget-family-installed.png) |

**Windows 11 folder colors:** In **Icons → Add or Remove Icons**, search for `Win11`. Choose **Shared icon pack** for the base icons or **All Plus! folder colors** for the 19 palettes. Click **Install family**, then choose the result in **Icons** or **Customize → Icon pack**.

| Icon family catalog | Shared Win11 artwork |
| --- | --- |
| [![Icon catalog with Tela, Tela Circle, WhiteSur Icons and Colloid Icons and build profile selectors](image/guide/icon-catalog.png)](image/guide/icon-catalog.png) | [![Win11 search result with Shared icon pack selected and an Install family action](image/guide/win11-family.png)](image/guide/win11-family.png) |

[↑ All tasks](#theme-studio-plus-illustrated-guide) · [Next: Terminal](#terminal)

## Terminal

### Choose colors, a prompt and a font

1. Open **Terminal**. Choose **GNOME Terminal**, **Tilix** or **Ptyxis** if it’s available. Studio changes the default profile; Ptyxis shares its font across profiles. For another emulator, see [portable colors](#portable-colors).
2. Choose the **Shell** you actually use: Bash or Zsh. Pick **Prompt** before fine-tuning the other controls, because the two Titus prompts also suggest colors and a font.
3. Choose a **Colors** palette. Click a swatch to change the background, text, cursor or one of the 16 normal and bright colors. **Reset colors** reloads the selected palette in the preview; it doesn’t undo a change you already applied.
4. Choose a **Font** and **Font size**. For any part you don’t want to change, select **Keep current**. The preview uses example commands, not your personal files.
5. Click **Apply terminal theme**. Review any installation requests, then **open a new terminal window**. A prompt change affects new interactive sessions of that shell, even in a different terminal app.

![Terminal settings for GNOME Terminal and Bash with Titus Rounded, GNOME Dark, DroidSansM Nerd Font at 10 pt, live preview, color swatches and Install fonts](image/guide/terminal.png)

| If you want… | Choose under Prompt |
| --- | --- |
| Username, host, path and Git status | **Starship · Developer** |
| A short path and prompt symbol | **Starship · Compact** |
| A segmented bar with a clock and project details | **Starship · Titus Rounded** or **Starship · Titus Sharp** |
| No Starship installation | **Classic user@host** or **Minimal path** |
| To stop using Studio’s prompt | **Remove Studio prompt**; set **Colors** and **Font** to **Keep current**, then apply |

[Compare all seven palettes](GALLERY.md#terminal-palettes). To reverse the last terminal change or recover an interrupted one, select **Undo terminal change** and open another window. This leaves your desktop Undo, installed fonts and Starship in place.

### Titus prompts

1. Choose **Starship · Titus Rounded** or **Starship · Titus Sharp**. Both show the same information. Only the ends of the bar differ.
2. For the example below, keep **GNOME Dark** and **DroidSansM Nerd Font** at **10 pt**. To change only the prompt, set **Colors** and **Font** back to **Keep current** after choosing Titus.
3. Apply and open a new window. At home you’ll see your name, location and time. Enter a Git project to see its branch and status. Language versions appear when the project and tools support them.

| Rounded | Sharp |
| --- | --- |
| [![Live Bash prompt with rounded ends showing the home directory, then the main branch and a staged file in a Node.js project](image/README/terminal/bash-titus-rounded.png)](image/README/terminal/bash-titus-rounded.png) | [![Same Git example with pointed ends around the username and clock](image/README/terminal/bash-titus-sharp.png)](image/README/terminal/bash-titus-sharp.png) |

[Read the status symbols in these examples](GALLERY.md#titus-prompts).

### Portable colors

1. Choose **Other terminal · shell colors (OSC)** and your shell. This works only if your emulator accepts color changes from the shell.
2. Pick the palette and prompt, then apply. Set the font in the terminal’s own preferences; Studio’s font controls are disabled for this target.
3. Start a new shell. If colors do not change, use the emulator’s own color settings. Applying native profile colors later removes Studio’s portable color override for the selected shell.

### Fonts

1. In **Terminal**, scroll to **Install fonts**. Search the lower list for a family. This list installs fonts; the upper **Font** field chooses what the terminal will use.
2. Read the source note below the list and click **Install…**. Studio reuses installed fonts and asks before installing missing ones.
3. To use the result, select it in the upper **Font** field, set a size and apply. Set **Prompt** and **Colors** to **Keep current** if you only want a font change.

| Online, for this account | System package, for all users |
| --- | --- |
| [![Cascadia Code marked Online in Install fonts, with a separate Violet terminal preview above](image/guide/fonts-online.png)](image/guide/fonts-online.png) | [![Microsoft Core Fonts marked System package with the Debian and Ubuntu license and administrator notice](image/guide/fonts-microsoft.png)](image/guide/fonts-microsoft.png) |

- **Bundled:** Choose one family or **All 10 bundled Nerd Font families**. The regular DroidSansM face used in the Titus example is listed separately from the Mono set.
- **Online:** Cascadia Code, Cascadia Mono, MesloLGS, CaskaydiaCove and Iosevka are available as verified personal downloads.
- **Microsoft Core Fonts:** On supported Debian and Ubuntu systems, review the administrator and license prompts in the terminal. If you don’t have administrator access, choose a per-user alternative. For terminal use, try Courier New from the Microsoft package.

### Terminal troubleshooting

| What you see | What to do |
| --- | --- |
| Boxes instead of separators | Choose a Nerd Font in the active terminal profile. For Titus, use **DroidSansM Nerd Font**, not the similarly named Mono variant. |
| No branch or language version | Try a project directory. A short prompt at home is normal. |
| The old prompt is still visible | Open a new window and check that the shell you selected is the one you use. Check the active terminal profile as well. |
| No Titus choices | Close Studio, [update it](../README.md#getting-started), then reopen **Terminal**. |

[↑ All tasks](#theme-studio-plus-illustrated-guide) · [Next: Sounds](#sounds)

## Sounds

### Preview and apply a scheme

1. Open **Sounds**. The status at the top shows the **active** scheme and whether events and login playback are on. Choosing another scheme in the list lets you inspect it without applying it.
2. Choose **Nature** to try the sounds paired with Falling Leaves. Search by event or filename, or use **All events** to filter by Session, Windows, Alerts, Controls, Devices or Edited.
3. Press ▶ beside an event to hear its clip. **System fallback** means the scheme has no assigned clip for that event.
4. Choose **Keep login setting**, **Play on login** or **Remove login sound**. Keeping the setting preserves whether playback is enabled, not the old clip. To enable playback, the new scheme needs a sign-in clip.
5. Click **Apply sound theme**. The status updates. Applying a scheme enables event sounds and input feedback, but doesn’t change your volume. Applications decide which events to play.

![Sounds with Nature selected for preview, Play on login chosen, the active system status and individual play, folder and undo buttons](image/guide/sounds.png)

### Change one alert or use your own folder

1. Choose the scheme you want to edit. Click the **folder icon** beside an event, then choose a local WAV or Ogg Vorbis file up to 16 MiB.
2. Choose **Edited** to review replacements. The curved arrow on a row clears that assignment; **Undo last change** reverses the last applied desktop change instead.
3. To start from a folder, select **Custom folder**, then **Choose folder…** or enter a path and press Enter. Use names such as `desktop-login.ogg`, `dialog-error.wav` or `device-added.oga`. Some legacy names, including `Windows XP Error.wav`, are recognized too.
4. Check your login choice again and select **Apply sound theme**. To return to the desktop’s own sounds and remove Studio’s login action, use **System defaults**.

| Keep the login choice | Review one override | Import a folder |
| --- | --- | --- |
| [![Session filter showing sign-in, sign-out and service events with Keep login setting selected](image/guide/sound-login.png)](image/guide/sound-login.png) | [![Edited filter showing the single Dialog error replacement and its enabled reset arrow](image/guide/sound-overrides.png)](image/guide/sound-overrides.png) | [![Custom folder pointing to Music/Notifications, with desktop-login.ogg recognized for Sign in](image/guide/custom-sounds.png)](image/guide/custom-sounds.png) |

### Plus! pairings

The 19 palette cards share 18 themed sound sets. These are RTD’s suggested matches. You can substitute another scheme or uncheck **Sound theme** before applying a palette.

<details>
<summary>Show all 19 palette and sound pairings</summary>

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

</details>

### OS Look pairings

Light and dark variants use the same sounds. **Windows 95 Classic** pairs The Microsoft Sound with Windows NT logoff. **Windows 10** uses the supplied Windows logon and logoff clips. Both use the Windows 98 scheme for other events. **Mac** uses Utopia as a stylistic match.

[↑ All tasks](#theme-studio-plus-illustrated-guide) · [Next: Customize](#customize)

## Customize

Use this page when you want several independent changes in one Undo step. For example, to change folders and highlights without changing windows or the panel:

1. Open **Customize**. Choose **Chicago95** under **Icon pack** and **orange** under **Accent**. Leave **Applications / GTK**, **GNOME Shell**, **Cursor** and **Appearance** on **Keep current**.
2. Leave the wallpaper field blank to keep your background, or choose **Browse…** for a personal image.
3. If you picked an application theme, leave **Apply GTK4 / Libadwaita CSS when available** checked to include compatible modern apps. Uncheck it to leave GTK 4 styling alone.
4. Click **Apply selected elements**. If an installed choice is missing, click **Refresh installed variants** and try again. **GNOME default** clears a custom Shell theme; **Keep current** doesn’t.

![Customize with the Chicago95 icon pack and orange accent selected, all other dropdowns set to Keep current and no wallpaper path](image/guide/customize.png)

## Library and recovery

### Save and reuse a look

1. Set the combination you want to remember. Use a wallpaper file you’ll keep in place.
2. Open **Library → Save Current Look**, type a name such as `workday-blue` and click **Save**. Use up to 64 lowercase letters, digits or hyphens, starting with a letter or digit. Confirm before replacing an existing name.
3. Under **Apply a Saved Look**, choose the name and click **Apply**. Studio restores the appearance combination and can reinstall missing families it managed.

![Library with workday-blue saved and selected, an Apply button, Live Theme Updates and desktop recovery actions](image/guide/library.png)

A saved look remembers appearance choices such as the widget and Shell styles, icon pack, pointer, mode, accent, wallpaper path and recognized family profiles. It is **not** a backup of your dock layout, extensions, personal photos, sounds or terminal. Applying it is a full appearance change.

### Undo, recover or reset

| Situation | Steps |
| --- | --- |
| You just changed the desktop, wallpaper or sounds | Choose **Last Appearance Change → Undo**. This restores one previous state, not a list of earlier changes. |
| Studio closed during an operation | Choose **Interrupted Change → Recover** before trying again. It’s disabled when there is no unfinished change. |
| You changed the terminal | Choose **Terminal → Undo terminal change**. This also handles interrupted terminal changes. |
| You want to remove a family | Switch away from its active variants. Under **Installed Families → Remove a Family**, choose the name, click **Remove…** and review the confirmation. |
| You need a personal launcher | Choose **Theme Studio Plus! → Add Shortcut**. If you started from a checkout, keep it in place. |

![Lower Library page showing Undo, disabled Recover, unlock recovery, Dracula removal, Add Shortcut and two distinct reset actions](image/guide/library-recovery.png)

**Reset is different from Undo.** It starts from desktop defaults rather than the previous combination.

1. Scroll to **Reset Appearance**. Select **Reset…** beside **Distribution Defaults**, or choose **Ubuntu Defaults (Yaru)** if the Yaru widgets and icons are installed.
2. Review the confirmation. Reset sets aside personal GTK styles and clears appearance preferences, including button placement, background and any active Studio sound scheme. Installed themes and bookmarks stay in place.
3. If **Also quit Files** is offered, finish transfers before checking it. Select **Reset**, then reopen affected apps. To reverse the reset, use **Last Appearance Change → Undo** before another change.

![Distribution reset confirmation explaining that personal GTK styles are set aside, with Cancel and Reset choices](image/guide/reset-dialog.png)

### Live theme updates in Files

1. If Files still shows an old style, finish file transfers. Click **Restart Files…** when it appears after applying a style, or quit and reopen Files completely. Restarting closes all Files windows and opens Home.
2. For future changes, select **Library → GNOME Files → Live Theme Updates → Enable…**. Review the prompt. Studio may offer to install a missing Files integration package.
3. Quit and reopen Files once to load the extension. Later Studio changes and Undo can then update open Files windows. To stop, click **Disable…** and quit Files once more.

![Enable live themes in Files confirmation: the monitor watches completed Studio changes, not documents, and requires one restart](image/guide/live-files.png)

This integration is for native GNOME Files 43 or newer. An older stylesheet loaded at startup may still require a restart after reset. Other applications can also cache styling or draw their own interface.

### Shell theme after unlock

1. GNOME uses its own lock-screen appearance. If the **desktop** panel stays wrong after unlocking, open **GNOME Shell Themes** and select **Reapply** on your chosen style.
2. If Studio identifies a conflicting extension, review the names. **Disable and apply** disables only those extensions; it doesn’t uninstall them. Cancel if you want the other extension to control the theme.
3. If the issue continues, select **Library → Shell Theme After Unlock → Enable…**. Review **Install and continue**. Sign out and back in once if GNOME hasn’t discovered the extension.
4. Lock and unlock to check. To stop the check, disable **RTD Shell Theme Recovery** in GNOME Extensions or use Undo immediately after enabling it.

![Optional Shell Theme Recovery confirmation describing the User Themes requirement and the one-time check after unlocking](image/guide/shell-unlock-recovery.png)

[↑ All tasks](#theme-studio-plus-illustrated-guide) · [Next: Troubleshooting](#troubleshooting)

## Troubleshooting

| Problem | Try this |
| --- | --- |
| Studio asks for a missing tool | Review the named packages. **Install and continue** resumes the selection after a successful repair. You can cancel and try again later. |
| Extension activation is pending | Unlock the session. If the extension is new, sign out and back in once. Check GNOME Extensions for errors before retrying. |
| The accent control is unavailable | Native accents require GNOME 47 or later. Try **Plus! → Window tint** on compatible apps instead. |
| An app ignores the theme | Reopen it. A GTK 3 style alone won’t necessarily affect modern apps. Sandboxed apps and apps with their own controls may look different. |
| A personal slideshow stops | Check that the originals still exist and are accessible. Rebuild the selection if you moved them. |
| A background is black after an upgrade | Sign out and back in to refresh old RTD paths. For personal files, select the image again from its current location. |
| A removed theme is needed for Undo | Install the missing family again, then retry. |

## Text menu

1. Open a terminal in your GNOME session and run `rtd-theme-studio --terminal` without sudo.
2. Enter a number, then follow the prompts. For example, **1** lists Looks and asks for a look ID; **5** saves a combination; **13** configures the terminal.
3. Enter **0** at the main menu to exit. To undo, use **6** for desktop changes or **15** for terminal changes.

![Theme Studio text menu in GNOME Terminal with 15 numbered actions, 0 to exit and the Choose prompt](image/guide/text-menu.png)

**Don’t confuse the two commands:** `rtd-theme-studio --terminal` opens this menu. `plus-themes.sh --terminal` installs shared terminal software.

[Back to the guide index](#theme-studio-plus-illustrated-guide) · [Screenshot gallery](GALLERY.md) · [Command examples](COMMANDS.md) · [Engineering and architecture](MAINTENANCE.md)
