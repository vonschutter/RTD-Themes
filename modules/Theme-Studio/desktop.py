#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  desktop.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Preserve original layout and menu settings across Theme Studio Plus! changes.
#:: Value:        Preserve the previous user layout for Undo.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Preserve original layout and menu settings across Theme Studio Plus! changes.

Used by rtd-theme-studio apply-os win10-light and reset as the GNOME user.
Use rtd-theme-studio live-files on|off|status to manage the optional per-user
Files extension. Requires PyGObject and Nautilus 43+. Only installing the
loader needs admin consent. --noninteractive uses the normal unattended policy.
Compare the stored and current GVariant values, including rounded dock opacity.
A Shell-only switch releases RTD panel colors but keeps the current layout.
"""
from gnome_extensions import APPS_MENU, DOCK, PANEL, SHELL, UBUNTU_DOCK, USER_THEMES

DASH = {PANEL, DOCK, UBUNTU_DOCK, APPS_MENU}
DASH_SCHEMAS = {'org.gnome.shell.extensions.dash-to-dock', 'org.gnome.shell.extensions.dash-to-panel'}
LISTS = ('disabled-extensions', 'enabled-extensions')


def restyle_panel(studio, previous, shell_name):
    """Release RTD's fixed panel paint without moving it or overriding manual edits.

    Dash to Panel draws the background and ungrouped labels with inline styles.
    Only update values still owned by the last OS Look, recording the new
    applied values so both Undo and the next full layout can restore them.
    """
    from gnome_extensions import SCHEMAS, shell_colors, shell_stylesheets
    from gtk4_styles import palette_ink
    schema = SCHEMAS[PANEL][0]
    preferences = previous.get('preferences', [])
    if not any(row[0] == schema for row in preferences):
        return [], previous
    paths = shell_stylesheets(studio.home, studio.data, shell_name)
    sample = shell_colors(shell_name, paths[0] if paths else '')
    ink = repr(palette_ink(sample['bar']))
    values = {'trans-use-custom-bg': 'false', 'trans-use-custom-opacity': 'false',
              'group-apps-label-font-color': ink, 'group-apps-label-font-color-minimized': ink}
    changes, updated = [], []

    for group, key, before, applied in preferences:
        if (group == schema and key in values and applied != values[key]
                and studio.settings.has(group, key) and studio.settings.get(group, key) == applied):
            applied = values[key]
            changes.append((group, key, applied))
        updated.append([group, key, before, applied])

    return changes, dict(previous, preferences=updated)


def transition(settings, changes, previous, layout):
    """Fold removal of the previous layout into the incoming transaction.

    Save the user's actual pre-layout preferences, not a series of intermediate
    Mac/Windows states. Never restore an unrelated extension list wholesale.
    """
    from gi.repository import GLib

    def unpack(value):
        """Decode the stored desktop setting before restoration."""
        return GLib.Variant.parse(None, value, None, None).unpack()

    incoming = {(schema, key): value for schema, key, value in changes}
    original = {}

    for schema, key, before, applied in previous.get('preferences', []):
        if schema not in DASH_SCHEMAS or not settings.has(schema, key):
            continue
        # GLib prints doubles such as 0.8 as 0.80000000000000004.
        if unpack(settings.get(schema, key)) == unpack(applied):
            original[schema, key] = before

    # Return settings we no longer own (including inactive dock/panel settings).
    restore = [(schema, key, value) for (schema, key), value in original.items()
               if (schema, key) not in incoming]
    baseline = {}
    if layout:
        baseline['preferences'] = [
            [schema, key, original.get((schema, key), settings.get(schema, key)), value]
            for (schema, key), value in incoming.items() if schema in DASH_SCHEMAS]

    for key in LISTS:
        if not settings.has(SHELL, key):
            continue
        if layout:
            baseline[key] = previous.get(key, [item for item in unpack(settings.get(SHELL, key)) if item in DASH])
            if layout == 'dock' and key in previous:
                values = unpack(incoming.get((SHELL, key), settings.get(SHELL, key)))
                if APPS_MENU in previous[key] and APPS_MENU not in values:
                    values.insert(0, APPS_MENU)
                elif APPS_MENU not in previous[key] and APPS_MENU in values:
                    values.remove(APPS_MENU)
                incoming[SHELL, key] = GLib.Variant('as', values).print_(True)
        elif key in previous:
            current = settings.get(SHELL, key)
            values = unpack(incoming.get((SHELL, key), current))
            values = [item for item in values if item not in DASH]
            # Keep the theme loader last when restoring a pre-layout dock.
            insert = len(values)
            if key == 'enabled-extensions' and (SHELL, key) in incoming and values[-1:] == [USER_THEMES]:
                insert -= 1
            values[insert:insert] = [item for item in previous[key] if item in DASH]
            if values != unpack(current):
                incoming[SHELL, key] = GLib.Variant('as', values).print_(True)

    # A mode-provided Ubuntu Dock must be suppressed before the replacement
    # starts. Restore it only after the replacement has been disabled.
    order = LISTS if layout else reversed(LISTS)
    toggles = [(SHELL, key, incoming.pop((SHELL, key))) for key in order if (SHELL, key) in incoming]
    return restore + [(s, k, v) for (s, k), v in incoming.items()] + toggles, baseline


# Same category IDs as Core's gnome::organize_overlay_menu. Unlike the legacy
# helper, preserve the user's folder order, additions, names and exclusions.
CATEGORIES = {
    'accessories': ('Accessories', ['Utility']),
    'chrome-apps': ('Chrome Apps', ['chrome-apps']),
    'games': ('Games', ['Game']),
    'graphics': ('Graphics', ['Graphics']),
    'internet': ('Internet', ['Network', 'WebBrowser', 'Email']),
    'office': ('Office', ['Office']),
    'programming': ('Programming', ['Development']),
    'science': ('Science', ['Science']),
    'sound---video': ('Sound & Video', ['AudioVideo', 'Audio', 'Video']),
    'system-tools': ('System Tools', ['System', 'Settings']),
    'universal-access': ('Universal Access', ['Accessibility']),
    'wine': ('Wine', ['Wine', 'X-Wine', 'Wine-Programs-Accessories']),
    'OEM': ('OEM', ['OEM']),
    '3D-Printing': ('3D-Printing', ['3D-Printing', 'CAD', '3DGraphics']),
    'Cloud': ('Cloud', ['Cloud-Management', 'Cloud', 'aws', 'azure', 'gcp']),
    'RTD': ('RTD', ['X-RTD']),
}


def ensure_overview(settings):
    """Keep categorization independent of theme undo, including on first use."""
    schema = 'org.gnome.desktop.app-folders'
    if not settings.has(schema, 'folder-children') or not settings.source.lookup(schema + '.folder', True):
        return
    grid = settings.setting(schema)
    if not grid.is_writable('folder-children'):
        return
    existing = grid.get_strv('folder-children')
    result = list(existing)

    for folder_id, (title, categories) in CATEGORIES.items():
        folder = settings.Gio.Settings.new_with_path(
            schema + '.folder', f'/org/gnome/desktop/app-folders/folders/{folder_id}/')
        if not folder.get_string('name') and folder.is_writable('name'):
            folder.set_string('name', title)
        current = folder.get_strv('categories')
        if not current and not folder.get_strv('apps') and folder.is_writable('categories'):
            folder.set_strv('categories', categories)
        elif folder_id == 'RTD' and 'X-RTD' not in current and folder.is_writable('categories'):
            folder.set_strv('categories', [*current, 'X-RTD'])
        if folder_id not in existing:
            result.append(folder_id)

    if result != existing:
        grid.set_strv('folder-children', result)
    settings.Gio.Settings.sync()


def live_files(studio, action):
    """Manage only our extension link. Never run or replace an unrelated module."""
    from pathlib import Path
    from studio import StudioError
    import theme_requirements as requirements

    source = Path(__file__).resolve().with_name('rtd_live_files.py')
    target = studio.data / 'nautilus-python/extensions' / source.name
    owned = target.is_symlink() and target.readlink() == source
    if action == 'status':
        return 'on' if owned and source.is_file() else 'off'
    studio.safe(target.parent)
    if not owned and (target.exists() or target.is_symlink()):
        raise StudioError(f'Another extension exists at {target}. Move it aside before retrying.')
    if action == 'off':
        if owned:
            if not requirements.confirm('Remove only the Theme Studio extension link for this account? '
                                        'The system package will stay installed.',
                                        title='Disable live themes in Files?', action='Disable'):
                raise requirements.Cancelled('Live updates left enabled.')
            target.unlink()
        return 'Live updates disabled. Quit and reopen Files once to unload the extension.'
    if action != 'on' or not source.is_file():
        raise StudioError('The Files extension is missing. Update RTD Themes before retrying.')
    if not requirements.system_tool('nautilus'):
        raise StudioError('Live updates require GNOME Files (Nautilus 43 or newer).')
    if not owned and not requirements.confirm(
            'Load Theme Studio’s stylesheet monitor in Files for your account? It watches completed theme '
            'changes, not your documents. Restart Files once after enabling. No windows will close now.',
            title='Enable live themes in Files?', action='Enable'):
        raise requirements.Cancelled('Live updates left disabled.')
    requirements.require('nautilus-python')
    with studio.lock():
        if not owned:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source)
    return 'Live updates enabled. Finish transfers, then quit and reopen Files once to load the extension.'
