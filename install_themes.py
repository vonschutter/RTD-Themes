"""Stage the standalone system installation. Invoked by plus-themes.sh --install."""
from contextlib import ExitStack
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE / 'modules/Theme-Studio'))
import theme_archives


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build_icons(pack, icons, name):
    """Assemble WhiteSur and Vimix data without executing archived installers."""
    src = pack / 'src'
    vimix = name == 'Vimix'
    colors = (src if vimix else pack) / 'colors'
    places = 'scalable/places' if vimix else 'places/scalable'
    for mode in ('', '-dark'):
        base = icons / (name + mode)
        base.mkdir()
        for notice in ('COPYING', 'AUTHORS'):
            shutil.copyfile(pack / notice, base / notice)
        index = (src / 'index.theme').read_text()
        index = index.replace('Name=' + ('%NAME%' if vimix else name), 'Name=' + base.name)
        (base / 'index.theme').write_text(index)
        for folder in src.iterdir():
            if folder.name in ('cursors', 'colors') or not folder.is_dir():
                continue
            shutil.copytree(folder, base / folder.name, symlinks=True)
            if folder.name != 'symbolic':
                (base / (folder.name + '@2x')).symlink_to(folder.name)
        if vimix:
            shutil.copytree(src / 'cursors' / ('dist' + mode), base / 'cursors', symlinks=True)
        if mode:
            # Adjust only the small foreground icons, not the application artwork.
            for image in base.glob('*/*/*.svg'):
                if image.is_symlink() or 'scalable' in image.parts:
                    continue
                data = image.read_bytes()
                if vimix:
                    dark = data.replace(b'#565656', b'#aaaaaa').replace(b'#727272', b'#aaaaaa')
                else:
                    dark = data.replace(b'#363636', b'#dedede')
                if data != dark:
                    image.write_bytes(dark)
        # Some aliases have since acquired their own artwork. Keep that artwork.
        for alias in (pack / 'links').rglob('*'):
            if alias.is_symlink():
                dest = base / alias.relative_to(pack / 'links')
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not os.path.lexists(dest):
                    dest.symlink_to(alias.readlink())
        # Reuse the base for unchanged artwork rather than making 28 full copies.
        for color in colors.glob('color-*'):
            variant = icons / (name + color.name.removeprefix('color') + mode)
            shutil.copytree(base / places, variant / places, symlinks=True)
            for image in color.glob('*.svg'):
                dst = variant / places / image.name
                dst.unlink(missing_ok=True)
                shutil.copyfile(image, dst)
            (variant / 'index.theme').write_text(
                f'[Icon Theme]\nName={variant.name}\nInherits={base.name}\nDirectories={places}\n'
                f'\n[{places}]\nSize=64\nContext=Places\nMinSize=32\nMaxSize=512\nType=Scalable\n')


def extract_icons(source, icons):
    catalog = json.loads((source / 'modules/Theme-Studio/packs.json').read_text())['archives']
    archives = sorted((source / 'icon').glob('*.7z'))
    expected = {key for key in catalog if key.startswith('icon/')}
    require(archives and {str(p.relative_to(source)) for p in archives} == expected,
            'Icon archives do not match packs.json. Check the download and retry.')
    icons.mkdir()
    for archive in archives:
        print(f'Extracting {archive.name}...', flush=True)
        with tempfile.TemporaryDirectory(dir=icons.parent) as tmp:
            pack = theme_archives.extract(archive, catalog['icon/' + archive.name], Path(tmp), install=False)
            if archive.stem in ('WhiteSur-icon-theme', 'vimix-icon-theme'):
                build_icons(pack, icons, 'Vimix' if archive.stem.startswith('vimix') else 'WhiteSur')
            else:
                indexes = list(pack.glob('*/index.theme'))
                require(indexes, f'No icon themes in {archive.name}')
                for index in indexes:
                    theme = index.parent
                    (theme / 'icon-theme.cache').unlink(missing_ok=True)
                    theme.rename(icons / theme.name.replace('Windiows-', 'Windows-'))

    # Flatery variants share files via relative links to their sibling base.
    for folder, dirs, files in os.walk(icons):
        for name in dirs + files:
            path = Path(folder) / name
            if path.is_symlink():
                target = path.resolve()
                require(not path.readlink().is_absolute() and target.is_relative_to(icons),
                        f'Unsafe icon link: {path}')
                if not target.exists():
                    # Several upstream aliases point at artwork absent from
                    # the pack. Let GTK fall back to the inherited theme.
                    path.unlink()
            else:
                path.chmod(0o755 if name in dirs else 0o644)
    return sorted(p.name for p in icons.iterdir())


def check_checkout(live, previous):
    if not live.exists():
        return
    require(previous and (live / '.git').is_dir() and not (live / '.git').is_symlink(),
            f'Existing {live} is not a standalone RTD install. Back it up and move it aside first.')

    def git(*args):
        return subprocess.check_output(['git', '-C', live, *args], text=True).strip()

    require(git('rev-parse', 'HEAD') == previous.get('revision') and
            git('branch', '--show-current') == 'main' and
            git('branch', '--format=%(refname:short)') == 'main' and not git('stash', 'list') and
            not git('status', '--porcelain', '--untracked-files=all', '--ignored'),
            f'Local changes in {live}. Back them up and restore the clean checkout before retrying.')


def wallpaper_xml(pictures, directory):
    # Older RTD installers already registered some paths in the OEM catalog.
    existing = set()
    legacy = directory / 'oem-backgrounds.xml'
    if legacy.is_file():
        existing.update(e.text for e in ET.parse(legacy).iter('filename'))
    catalog = ET.Element('wallpapers')
    for photo in pictures:
        if str(photo) in existing:
            continue
        entry = ET.SubElement(catalog, 'wallpaper')
        ET.SubElement(entry, 'name').text = photo.stem.replace('_', ' ')
        ET.SubElement(entry, 'filename').text = str(photo)
        ET.SubElement(entry, 'options').text = 'zoom'
    ET.indent(catalog)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">\n'
            '<!-- RTD Themes -->\n' + ET.tostring(catalog, encoding='unicode') + '\n')


def install(root, revision):
    base = root / 'opt/rtd'
    live, assets = base / 'themes', base / 'theme-assets'
    for path in (base, live, assets):
        require(not path.is_symlink(), f'Refusing redirected path: {path}')
    base.mkdir(exist_ok=True)
    receipt = assets / 'receipt.json'
    previous = json.loads(receipt.read_text()) if receipt.is_file() else {}
    require(not assets.exists() or previous.get('installer') == 'rtd-themes',
            f'Unrelated files at {assets}. Move them aside and retry.')
    managed = (base / '.rtd-install.json').is_file()
    if managed:
        print('Keeping the full RTD installation. Use rtd-self-update to update its applications.')
    else:
        check_checkout(live, previous)
    module = Path('modules/Theme-Studio')
    studio = (base if managed else live) / module
    check = studio if managed else SOURCE / module
    executable = studio / 'rtd-theme-studio'
    icon = studio / 'Media_files/rtd-theme-studio.svg'
    require(os.access(check / executable.name, os.X_OK) and (check / 'studio.py').is_file()
            and (check / 'Media_files' / icon.name).is_file(),
            'Missing Theme Studio. For full RTD, update the desktop or VDI profile with RTD Setup.')
    wallpapers = live / 'wallpaper'
    pictures = sorted(wallpapers / p.name for p in ((live if managed else SOURCE) / 'wallpaper').glob('*')
                      if p.is_file() and p.suffix.lower() in ('.jpg', '.jpeg', '.png'))
    require(pictures, 'The RTD wallpaper collection is missing.')
    share = root / 'usr/share'
    catalog = share / 'gnome-background-properties/rtd-themes.xml'
    desktop = share / 'applications/rtd-theme-studio.desktop'
    command = root / 'usr/local/bin/rtd-theme-studio'
    files = {catalog: wallpaper_xml(pictures, catalog.parent)}
    links = {share / 'backgrounds/RTD': wallpapers}
    links.update({share / 'wallpapers' / p.name: p for p in pictures})
    if not managed or not desktop.exists():
        files[desktop] = ('[Desktop Entry]\nType=Application\nName=RTD Themes\n'
                          'Comment=Open RTD Theme Studio to customize your desktop and terminal\n'
                          f'Exec="{executable}"\nTryExec={executable}\nIcon={icon}\nTerminal=false\n'
                          'Categories=Settings;DesktopSettings;X-RTD;\nX-RTD-Managed=true\n')
    links[command] = executable
    for path in files:
        require(not path.is_symlink() and (not path.exists() or
                ('X-RTD-Managed=true' if path == desktop else '<!-- RTD Themes -->') in path.read_text()),
                f'Refusing to overwrite {path}. Back it up and move it aside first.')

    stage = SOURCE.parent
    # A reader installation can retry in the same checkout. Do not mix
    # partial output from a failed extraction with the verified retry.
    new = Path(tempfile.mkdtemp(prefix='assets-', dir=stage))
    new.chmod(0o755)
    names = extract_icons(SOURCE, new / 'icons')
    for name in names:
        destination = share / 'icons' / name
        target = assets / 'icons' / name
        if os.path.lexists(destination) and not (destination.is_symlink() and destination.readlink() == target):
            destination = destination.with_name('RTD-' + name)
        links[destination] = target
    for path, target in links.items():
        require(not os.path.lexists(path) or (path.is_symlink() and path.readlink() == target),
                f'Local entry conflicts with RTD: {path}. Move it aside and retry.')
    for path in (*files, *links):
        require(path.parent.resolve() == path.parent, f'Redirected system directory: {path.parent}')

    (new / 'receipt.json').write_text(json.dumps(dict(installer='rtd-themes', revision=revision,
        managed=managed, icons=names, wallpapers=[p.name for p in pictures]), indent=2) + '\n')
    # Prepare everything first. Keep replaced trees until registration succeeds.
    with ExitStack() as undo:
        for src, dst in ([(new, assets)] if managed else [(SOURCE, live), (new, assets)]):
            if dst.exists():
                old = stage / ('previous-' + dst.name)
                dst.rename(old)
                undo.callback(old.rename, dst)
            src.rename(dst)
            undo.callback(dst.rename, src)
        for path, value in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                undo.callback(path.write_bytes, path.read_bytes())
            else:
                undo.callback(path.unlink, missing_ok=True)
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                candidate = Path(tmp) / path.name
                candidate.write_text(value)
                candidate.replace(path)
        for path, target in links.items():
            if not path.is_symlink():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(target)
                undo.callback(path.unlink)
            require(path.exists(), f'Broken registration: {path}')
        require(all((assets / 'icons' / name / 'index.theme').is_file() for name in names),
                'Incomplete icon installation.')
        undo.pop_all()
    print(f'Installed {len(names)} icon themes and {len(pictures)} wallpapers. '
          'Open RTD Themes from the menu or run rtd-theme-studio as your desktop user.')


if __name__ == '__main__':
    try:
        require(len(sys.argv) == 3, 'Run plus-themes.sh --install instead.')
        root = Path(sys.argv[1])
        require(SOURCE.name == 'themes' and SOURCE.parent.name.startswith('.rtd-themes.')
                and SOURCE.parent.parent == root / 'opt', 'Not a staged installer checkout.')
        with (root / 'opt/.rtd-themes.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            install(root, sys.argv[2])
    except theme_archives.MissingReader as error:
        print(error, file=sys.stderr)
        sys.exit(69)
    except (OSError, ValueError, RuntimeError, theme_archives.StudioError, ET.ParseError, subprocess.CalledProcessError) as error:
        sys.exit(f'RTD Themes: {error}')
