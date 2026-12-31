"""Prepare RTD Themes once for both standalone and managed installations.

Use bash plus-themes.sh --install for a standalone installation, or add
--root /path/to/test-root for an unprivileged test without host provisioning.
Core invokes --managed LIVE ASSETS PLAN REVISION from the verified checkout
to stage icons and verified Plus! audio and return registrations, never to publish live files. Include
the digest of a verified older catalog so upgrades preserve local edits.
Requires Python 3.10+, Studio and an archive reader. Live installation needs
administrator access. Standalone provisioning asks; managed mode follows
Setup's selection and runs without a second installer prompt.
"""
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

SOURCE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOURCE / 'modules/Theme-Studio'))
import theme_archives
import sound_themes
from studio import launcher
from wallpaper_catalog import legacy_catalog_digest, wallpaper_xml

CATALOG = Path('usr/share/gnome-background-properties/rtd-themes.xml')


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

    # Older launchers could create bytecode when a redirected tree was user-writable.
    # Do not silently drop it or arbitrary ignored files during a checkout replacement.
    require(git('rev-parse', 'HEAD') == previous.get('revision') and
            git('branch', '--show-current') == 'main' and
            git('branch', '--format=%(refname:short)') == 'main' and not git('stash', 'list') and
            not git('status', '--porcelain', '--untracked-files=all', '--ignored'),
            f'Local changes in {live}. Back them up and restore the clean checkout before retrying.')


def prepare(root, new, revision, managed):
    """Build the complete asset tree privately and describe final destinations."""
    base = root / 'opt/rtd'
    live, assets = base / 'themes', base / 'theme-assets'
    studio = (base if managed else live) / 'modules/Theme-Studio'
    check = SOURCE / 'modules/Theme-Studio'
    require(os.access(check / 'rtd-theme-studio', os.X_OK) and (check / 'studio.py').is_file()
            and (check / 'Media_files/rtd-theme-studio.svg').is_file(), 'Missing Theme Studio Plus!')
    wallpapers = live / 'wallpaper'
    pictures = sorted(wallpapers / p.name for p in (SOURCE / 'wallpaper').glob('*')
                      if p.is_file() and not p.is_symlink() and p.suffix.lower() in ('.jpg', '.jpeg', '.png'))
    require(pictures, 'The RTD wallpaper collection is missing.')
    share = root / 'usr/share'
    catalog = root / CATALOG
    desktop = share / 'applications/rtd-theme-studio.desktop'
    files = {catalog: wallpaper_xml(pictures, catalog.parent), desktop: launcher(studio)}
    links = {share / 'backgrounds/RTD': wallpapers}
    links.update({share / 'wallpapers' / p.name: p for p in pictures})
    if not managed:
        links[root / 'usr/local/bin/rtd-theme-studio'] = studio / 'rtd-theme-studio'
    if root == Path('/'):
        subprocess.run([sys.executable, '-I', '-B', SOURCE / 'modules/Theme-Studio/install_support.py',
                        *([] if managed else ['--ask'])], check=True)
    new.mkdir()
    new.chmod(0o755)
    print('Verifying and preparing Plus! event sounds...', flush=True)
    clip_count = sound_themes.extract(SOURCE, new / 'sounds')
    try:
        names = extract_icons(SOURCE, new / 'icons')
    except theme_archives.MissingReader:
        if root != Path('/'):
            raise
        import install_support
        install_support.install_reader(ask=not managed)
        shutil.rmtree(new / 'icons')
        names = extract_icons(SOURCE, new / 'icons')
    require(names and all((new / 'icons' / n / 'index.theme').is_file() for n in names),
            'Incomplete icon installation.')
    for name in names:
        destination = share / 'icons' / name
        target = assets / 'icons' / name
        if os.path.lexists(destination) and not (destination.is_symlink() and destination.readlink() == target):
            destination = destination.with_name('RTD-' + name)
        links[destination] = target
    (new / 'receipt.json').write_text(json.dumps(dict(installer='rtd-themes', revision=revision,
        managed=managed, icons=names, sounds={'archive': sound_themes.ARCHIVE_SHA256,
                                             'sets': len(sound_themes.FOLDERS), 'clips': clip_count},
        wallpapers=[p.name for p in pictures]), indent=2) + '\n')
    return files, links


def stage_managed(live, assets, plan, revision):
    root = live.parent.parent
    require(live == root / 'opt/rtd' and assets.name == 'theme-assets'
            and assets.parent.name == 'tree' and assets.parent.parent == plan.parent
            and plan.parent.parent == root / 'opt' and plan.parent.name.startswith('.rtd-build-'),
            'Run the managed installer through RTD Setup.')
    new = plan.parent / assets.name
    files, links = prepare(root, new, revision, True)
    entries = {str(path.relative_to(root)): ['file', value] for path, value in files.items()}
    if assets.exists():
        # Older standalone installers could add assets to a managed tree.
        # Adopt only a matching, unmodified overlay in the disposable candidate.
        marker = assets / 'receipt.json'
        require(not assets.is_symlink() and not marker.is_symlink() and marker.is_file(),
                'Unrecognized theme-assets directory; back it up first.')
        old = json.loads(marker.read_text())
        require(old.get('installer') == 'rtd-themes' and old.get('managed') is True,
                'Standalone or unrelated themes already installed; back up the existing installation first.')
        # Older overlays had only icons. Never adopt unexpected or edited audio.
        folders = ['icons']
        if 'sounds' in old:
            require(isinstance(old['sounds'], dict) and old['sounds'].get('archive') == sound_themes.ARCHIVE_SHA256,
                    'Unrecognized sound collection. Back up theme-assets first.')
            folders.append('sounds')
        require({p.name for p in assets.iterdir()} == {'receipt.json', *folders},
                'Unrecognized theme-assets directory; back it up first.')
        for name in folders:
            previous = assets / name
            require(previous.is_dir() and not previous.is_symlink() and
                    subprocess.run(['diff', '-qr', '--no-dereference', previous, new / name]).returncode == 0,
                    f'Existing {name} differ. Back up theme-assets and move it aside before retrying.')
        # Older overlays registered this file outside Core's receipt. Supply a
        # one-time precondition, not permission to overwrite arbitrary XML.
        prior = legacy_catalog_digest(root / CATALOG, live / 'themes/wallpaper', old.get('wallpapers'))
        if prior:
            entries[str(CATALOG)].append(prior)
        shutil.rmtree(assets)
    new.rename(assets)
    entries.update({str(path.relative_to(root)): ['link', str(value)] for path, value in links.items()})
    plan.write_text(json.dumps(entries))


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
    require(not (base / '.rtd-install.json').exists(), 'Use RTD Setup for a managed installation.')
    check_checkout(live, previous)
    stage = SOURCE.parent
    new = stage / 'assets'
    files, links = prepare(root, new, revision, False)
    desktop = root / 'usr/share/applications/rtd-theme-studio.desktop'
    for path in files:
        require(not path.is_symlink() and (not path.exists() or
                ('X-RTD-Managed=true' if path == desktop else '<!-- RTD Themes -->') in path.read_text()),
                f'Refusing to overwrite {path}. Back it up and move it aside first.')

    for path, target in links.items():
        require(not os.path.lexists(path) or (path.is_symlink() and path.readlink() == target),
                f'Local entry conflicts with RTD: {path}. Move it aside and retry.')
    for path in (*files, *links):
        require(path.parent.resolve() == path.parent, f'Redirected system directory: {path.parent}')

    # Prepare everything first. Keep replaced trees until registration succeeds.
    with ExitStack() as undo:
        for src, dst in [(SOURCE, live), (new, assets)]:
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
                candidate.write_text(value, encoding='utf-8')
                candidate.chmod(0o644)
                candidate.replace(path)
        for path, target in links.items():
            if not path.is_symlink():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(target)
                undo.callback(path.unlink)
            require(path.exists(), f'Broken registration: {path}')
        undo.pop_all()
    print('Installed RTD icons, wallpapers and Plus! sounds. '
          'Open Theme Studio Plus! from the menu or run rtd-theme-studio as your desktop user.')


if __name__ == '__main__':
    try:
        os.umask(0o022)
        managed = sys.argv[1:2] == ['--managed']
        require(len(sys.argv) == (6 if managed else 3), 'Run plus-themes.sh --install instead.')
        root = Path(sys.argv[2]).parent.parent if managed else Path(sys.argv[1])
        if managed:
            stage_managed(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5])
        else:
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
