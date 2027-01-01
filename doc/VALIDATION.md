# RTD Themes validation

[Theme Studio guide](README.md) · [Screenshot gallery](GALLERY.md) · [Source mirror](SOURCES.md)

[Installer, payload and update contracts](MAINTENANCE.md)

## Reproduce the checks

Run these commands from the **RTD-Themes repository root**, not the module directory. Use a normal desktop account. The archive flag includes the bundled theme, Plasma and Nerd Font tests.

```bash
for suite in modules/*/tests; do
    RTD_TEST_ARCHIVES=1 python3 -B -m unittest discover -s "$suite" || break
done
bash -n plus-themes.sh
bash -n modules/Theme-Studio/rtd-theme-studio
shellcheck -S warning modules/Theme-Studio/rtd-theme-studio
python3 ../RTD-Core-Admin-Tools/core/sync-module-bootstraps.py --check --modules modules
```

The last command needs a sibling RTD-Core-Admin-Tools checkout. Keep RTD-Desktop-Admin-Tools alongside it for the extension-repair tests. Some checks skip when a sibling repository, display, GTK bindings or a required command is unavailable. Check the reported skip count when comparing runs. The tests use disposable homes and simulated or isolated settings. No privileged installation is needed to run them.

To inspect the catalogs and launchers without applying a look:

```bash
./plus-themes.sh --studio list looks
./plus-themes.sh --studio list os
./plus-themes.sh --studio list plus
./plus-themes.sh --studio list catalog
./plus-themes.sh --studio list terminal
./plus-themes.sh --studio list sounds
./plus-themes.sh --studio list fonts
```

## Current release checks

Run the archive suite from a full checkout, not a sparse installed tree. The native slideshow parser check uses GnomeDesktop 3 in a separate process.

| Area | Coverage |
| --- | --- |
| [Wallpaper collections](../modules/Theme-Studio/tests/test_wallpapers.py) | All 8,460 category images and 957 RTD entries across eleven screen profiles, resolution matching, verified reuse, public download retries, local mirrors, GNOME XML, timing and Undo |
| [Sound themes](../modules/Theme-Studio/tests/test_sounds.py) | All 296 clips and 18 sets, per-event overrides, login handoff, isolated switching, opt-out, reset and recovery |
| [Studio presets](../modules/Theme-Studio/tests/test_presets.py) | Six OS looks, 19 layout-neutral Plus! palettes, switching layouts, compact title bars, app folders and Undo |
| [Extension handling](../modules/Theme-Studio/tests/test_gnome_extensions.py) and [launcher prerequisites](../modules/Theme-Studio/tests/test_launcher_dependencies.py) | Local and system installs, compatible releases, schema repair, cancellation and live activation |
| [Offline sources](../modules/Theme-Studio/tests/test_offline_sources.py) | All 33 catalog entries resolve to a matching local archive; corrupt archives fail and missing archives use the pinned fallback |
| [Terminal themes](../modules/Theme-Studio/tests/test_terminal_themes.py) | Native profiles, shell markers, Titus prompt rendering in Git repositories, rollback, font verification and consent |
| [Gallery rendering](../modules/Theme-Studio/tests/test_preview_memory.py) | Bounded thumbnails for 30 original looks and an actual GTK application launch with the Cairo renderer |
| Local packs and requirements | Selective changes, checksums, GTK styles, recovery, local readers, package approval, launcher icons and Plasma assets |
| [Standalone installer](../modules/Theme-Studio/tests/test_standalone.py) | Piped startup, payload inventory, safe ZIP expansion, all seven icon packs, wallpaper XML, menu and command registration, full RTD coexistence, rollback and conflict handling |
| Legacy terminal installer | Font installation before Starship, aliases and failure handling |

### Compare standalone and managed installations

Use two separate private roots. For managed mode, run `bash tests/test-rtd --local --root "$managed_root"` from the sibling Setup checkout. For standalone mode use the procedure below. Compare the icon and wallpaper lists in each `opt/rtd/themes/assets/receipt.json`, resolve the links under `usr/share/icons` and `usr/share/wallpapers`, and compare the launchers after substituting only the test root. Both commands must resolve to `opt/rtd/themes/modules/Theme-Studio/rtd-theme-studio`. The managed installation must not have a second Themes Git checkout. Run Core's `test_split_install.py` via unittest discovery for update, removal, conflict, repair and rollback coverage.

The migration test starts with an older Themes asset receipt and a GNOME wallpaper catalog not recorded by Core. When the OEM catalog already lists every image, the original RTD file contains an empty wallpaper list. The upgrade must register that file without duplicating OEM entries, reject local edits, and restore the old file and receipt on rollback.

### Test the standalone installer

Run these commands from the repository root as a normal user. This tests the streamed bootstrap against GitHub’s current `main` in a private directory. It does not use sudo, install packages or change your desktop. Allow about 5 GiB and use a disk-backed cache directory.

```bash
mkdir -p "$HOME/.cache/rtd-themes"
test_root=$(mktemp -d "$HOME/.cache/rtd-themes/test.XXXXXXXX") || exit 1
bash -s -- --install --root "$test_root" < plus-themes.sh
"$test_root/usr/local/bin/rtd-theme-studio" list plus --search leaves
cat "$test_root/opt/rtd/themes/assets/receipt.json"
```

Check that the receipt lists 40 icon variants, 87 RTD backgrounds and 846 category pictures. The `rtd_wallpapers.size` and `collection.size` values should agree for common sizes. For 5120×1440, expect 5120×1440 and 3440×1440 respectively. Repeat the update to check verified reuse, then change `RTD_WALLPAPER_SIZE` and verify that the names remain stable. After inspection remove only the temporary directory created above.

### Screenshots and manual checks

The [OS Look examples](GALLERY.md#os-look) were captured using a private Debian GNOME Shell 48.7 session, its own D-Bus and temporary settings. All six modes were applied in sequence, reopening Files between captures. Check the Apps menu, clock, task labels and Quick Settings in Classic Light and Dark. Switch from Classic Light to Orchis Dark via **GNOME Shell Themes**, then Undo. The taskbar should remain in place, but its colors must not stay fixed to the previous Shell theme.

The guide’s window captures, the Aurora Light desktop and the Mac Dark/Falling Leaves comparison use Debian GNOME Shell 48.7. The 18 original Plus! preview pairs use GNOME Shell 50.1. The sidebar has eleven pages. When refreshing screenshots, verify the installed revision first. Capture unmodified windows in a disposable profile. Check every linked image, control label, caption and alt description against the visible state, including selections and the status line. Never use a preview as evidence of an applied change. Check both separators in a mapped window and apply a same-named widget and Shell style independently. Files was also checked in isolated Debian and Ubuntu profiles; live updates require the optional Files integration.

**To check a release in a disposable GNOME session:**

1. Apply Slate Dark with Live Theme Updates disabled. Open Files and Calculator, switch GNOME to light and back to dark, and verify both windows change without restarting. Check that the close button stays circular. Apply a second Look and verify Undo restores the previous stylesheet and settings. Try the sidebar wide and narrow, including switching pages after filtering pictures. Apply Ember Dark and check the sidebar, orange folders, readable controls and **Restart Files…** confirmation. Verify that Undo restores the previous appearance.
2. Start with a personal app folder and the distribution’s usual dock. Apply **Mac · Light**, then **Windows 95 Classic · Light**. Check the button side, dock versus panel and title-bar height in a newly opened window.
3. Switch from **Mac · Dark** to **Aurora Light**. Check that the ordinary layout and pointer return. The categorized app overview should still contain the personal folder.
4. Apply **Mac · Dark**, then **Falling Leaves**. The wallpaper and folder colors should change without moving the dock or controls. Use **Undo last change** to return to Mac Dark.
5. Choose **Starship · Titus Rounded**. Check for **GNOME Dark**, **DroidSansM Nerd Font** and **10 pt**. Apply and open a new shell. Compare the prompt at home and in a Git repository with [the Bash screenshots](GALLERY.md#titus-prompts). Switch to **Titus Sharp** and open another shell. Only the ends should change. Use **Undo terminal change** and confirm that a new shell shows rounded ends again. Check that the desktop selection and personal startup-file edits remain intact.
6. In **Customize**, select only a wallpaper and apply it. Confirm that the other components did not change.
7. Apply **Orchis-Dark** under **Customize → GNOME Shell**. Lock and unlock the session. Check that the floating panel returns on the desktop, then reapply the same variant and verify that the dock and wallpaper are unchanged.

### Live Files updates

In a disposable desktop profile, enable **Library → GNOME Files → Live Theme Updates** before opening Files. Keep the same window open. Apply Ember Dark, change Appearance to light, choose a green accent, apply Aurora Light and use Undo. Verify that the surfaces and selection change without the Nautilus PID changing. Disable the extension and restart Files once to test removal. [Automated checks](../modules/Theme-Studio/tests/test_live_files.py) also cover cancelled installation, unrelated links, in-progress transactions and provider replacement.

### What was verified separately

- All 33 source families installed with the default build profile in disposable homes with Python network downloads blocked. The automated digest test alone does not build every family or profile.
- GNOME Shell switched between the six OS looks without a logout using installed extensions. With freshly downloaded per-user extensions and the global extension switch initially off, a private GNOME Shell 50 session activated User Themes and the correct layout for dock → panel → dock. Undo restored the panel. Native remote installation, cancellation, fallback and activation rejection were tested with simulated D-Bus responses. Updated extensions can still require a new session.
- In a private GNOME Shell 50.1 session, a test extension reset the stylesheet when returning from `unlock-dialog` to user mode. With User Themes last, the Orchis-Dark panel returned to a height of 38 logical pixels and a 3-pixel margin. Reapplying the same name also restored a deliberately cleared stylesheet. This tests Shell mode changes, not authentication.
- A separate test cleared the stylesheet **after** extensions finished loading. With [optional recovery](README.md#shell-theme-after-unlock) enabled, the panel returned from 32 pixels with no margin to 38 pixels with a 3-pixel margin. Normal unlock, immediate relock and explicitly choosing GNOME default did not trigger a recovery.
- A Debian GNOME 48.7 session had **Accent user theme** and **User Style** enabled together. In an isolated GNOME 50.1 session with the same extension code (test-only version declaration for Accent user theme), returning from lock mode replaced Orchis-Dark with the missing `Fluent-round-teal-Dark`. After **Disable and apply**, the Orchis panel survived three more mode changes without the recovery extension. Undo re-enabled both controllers.
- The Classic sample measured 24 logical pixels for a single-line header in GTK 3 and GTK 4. Subtitles, extra controls, application styling and accessibility settings can change this.
- Running Ptyxis and Tilix windows reported the selected background, foreground and ANSI green. GNOME Terminal writes were tested with the distribution schema in an isolated settings store. Bash, Zsh and the bundled Starship executable were exercised.
- The Titus screenshots show interactive Bash in VTE with a disposable home and Git repository. The shell loaded Studio’s startup block. Both captures use the same Node.js project, first with an untracked file and then with that file staged.
- Fontconfig verified ten offline Mono families (87 files) and the five additional online families. The system-wide Core Fonts path used simulated approval, package execution and verification. No Microsoft license was accepted by the tests.
- The native gallery check uses a 768 MiB peak budget. This is a process-level regression check, not a memory guarantee for a complete VM.

The [source and implementation notes](REFERENCES.md) cover the upstream projects, archive adaptations and licensing. A successful build or settings write does not guarantee identical rendering across distributions, GNOME versions or sandboxed applications.
