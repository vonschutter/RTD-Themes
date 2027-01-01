#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  install.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Prepare RTD Themes once for both standalone and managed installations.
#:: Value:        Use one preparation path for managed and standalone deployments.
#:: Usage:        Use plus-themes.sh; live publication requires administrator access.
#:: Examples:     bash plus-themes.sh --install --root "$HOME/.cache/rtd-stage"
#:: Dependencies: Git, Python 3.10+, Pillow, an archive reader and the verified checkout.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Prepare RTD Themes once for both standalone and managed installations.

Use bash plus-themes.sh --install for a standalone installation, or add
--root /path/to/test-root for an unprivileged test without host provisioning.
Both modes publish modules and assets under /opt/rtd/themes. Updates migrate
verified legacy assets and retarget their links without touching other data.
The bootstrap invokes --checkout LIVE_THEMES managed|standalone in a filtered
clone to reuse Git blobs. Keep the offline master library and adapt each picture
to the physical display with Pillow, preserving stable public paths.
Set RTD_WALLPAPER_SIZE=1920x1080 for redirected tests or unattended installs.
Core invokes --managed LIVE ASSETS PLAN REVISION from the verified checkout
to stage icons and verified Plus! audio and return registrations, never to publish live files. Include
the digest of a verified older catalog so upgrades preserve local edits.
Requires Python 3.10+, Studio and an archive reader. Live installation needs
administrator access. A competing standalone writer exits 75 before staging assets.
Standalone provisioning asks; managed mode follows
Setup's selection and runs without a second installer prompt.
"""
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

SOURCE = Path(__file__).resolve().parents[2]


def checkout(live, mode):
    """Populate a private, filtered clone using the installed tree as a blob cache.

    Only HEAD's tracked regular files are candidates; never copy live Git config
    or trust a receipt to establish identity. Git itself matches object IDs, so
    modified, stale and missing files cannot replace requested content. Keep the
    transient blobs outside the standalone Git receipt to avoid a second payload.
    """
    if mode not in ('managed', 'standalone') or not (SOURCE / '.git').is_dir():
        raise ValueError('Expected a private Themes clone and an installation mode.')
    git = ['git', '-c', 'credential.helper=', '-C', str(SOURCE)]
    patterns = ['/*', '!/AGENTS.md', '!**/tests/', '!/modules/Theme-Studio/dev/']
    if mode == 'standalone':
        patterns.append('!/modules/installer/install.json')
    else:
        patterns.append('!**/.gitignore')
    names = []
    if live.is_dir() and live.resolve() == live:
        tracked = subprocess.check_output([*git, 'ls-tree', '-rz', 'HEAD'])
        for item in tracked.split(b'\0'):
            if not item.startswith((b'100644 ', b'100755 ')):
                continue
            relative = os.fsdecode(item.split(b'\t', 1)[1])
            path = live / relative
            if (path.is_relative_to(live) and '\n' not in relative and path.is_file()
                    and path.resolve() == path):
                names.append(os.fsencode(path) + b'\n')
    with tempfile.TemporaryDirectory(dir=SOURCE.parent) as objects:
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_ASKPASS='',
                   GIT_OBJECT_DIRECTORY=objects,
                   GIT_ALTERNATE_OBJECT_DIRECTORIES=json.dumps(str(SOURCE / '.git/objects'), ensure_ascii=False))
        if names:
            print(f'Checking {len(names)} local files against main before downloading changes…', flush=True)
            subprocess.run([*git, '-c', 'core.looseCompression=0', 'hash-object', '-w',
                            '--no-filters', '--stdin-paths'], env=env, input=b''.join(names),
                           stdout=subprocess.DEVNULL, check=True)
        subprocess.run([*git, 'sparse-checkout', 'set', '--no-cone', *patterns], env=env, check=True)
        subprocess.run([*git, 'diff-index', '--quiet', 'HEAD', '--'], env=env, check=True)


# This first pass runs from a sparse clone before Studio modules are present.
if __name__ == '__main__' and sys.argv[1:2] == ['--checkout']:
    try:
        checkout(Path(sys.argv[2]), sys.argv[3])
    except (OSError, ValueError, IndexError, subprocess.CalledProcessError) as error:
        sys.exit(f'Cannot stage Theme Studio files: {error}')
    sys.exit(0)


sys.path.insert(0, str(SOURCE / 'modules/Theme-Studio'))
import theme_archives
import wallpapers as gallery
import sound_themes
from studio import file_digest, launcher
from wallpaper_catalog import legacy_catalog_digest, wallpaper_xml

CATALOG = Path('usr/share/gnome-background-properties/rtd-themes.xml')


def require(condition, message):
    """Stop preparation when an installation invariant fails."""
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
    """Extract icon assets into the staging directory."""
    catalog = json.loads((source / 'modules/Theme-Studio/packs.json').read_text())['archives']
    source = source / 'payload'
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

    # All editing has finished. Share only identical, read-only artwork within
    # this generation. Never link to an older installation or a user's files.
    artwork = {}
    for folder, _, files in os.walk(icons):
        for name in files:
            path = Path(folder) / name
            if path.suffix.lower() not in ('.png', '.svg') or path.is_symlink():
                continue
            original = artwork.setdefault(file_digest(path), path)
            if path == original:
                continue
            try:
                os.link(original, path.with_name('.rtd-' + name))
            except OSError:
                continue  # File systems without hard links keep their private copy.
            path.with_name('.rtd-' + name).replace(path)
    return sorted(p.name for p in icons.iterdir())


def check_checkout(live, previous):
    """Verify the source checkout before staging files."""
    if not live.exists():
        return
    require(previous and (live / '.git').is_dir() and not (live / '.git').is_symlink(),
            f'Existing {live} is not a standalone RTD install. Back it up and move it aside first.')

    def git(*args):
        """Run Git in the selected checkout."""
        return subprocess.check_output(['git', '-C', live, *args], text=True).strip()

    # Expanded files are outside Git. Only exclude exact, verified files; an
    # extra file anywhere, even in an ignored directory, must still block replacement.
    exclusions = []

    for name, digest in previous.get('expanded', {}).items():
        path = live / name
        require(path.is_relative_to(live) and path.resolve() == path and path.is_file()
                and file_digest(path) == digest, f'Local changes in {path}. Back it up before retrying.')
        exclusions.append(':(exclude,literal)' + name)

    # Older launchers could create bytecode when a redirected tree was user-writable.
    # Do not silently drop it or arbitrary ignored files during a checkout replacement.
    require(git('rev-parse', 'HEAD') == previous.get('revision') and
            git('branch', '--show-current') == 'main' and
            git('branch', '--format=%(refname:short)') == 'main' and not git('stash', 'list') and
            not git('ls-files', '--', 'assets') and
            not git('status', '--porcelain', '--untracked-files=all', '--ignored', '--', '.', ':(exclude)assets', *exclusions),
            f'Local changes in {live}. Back them up and restore the clean checkout before retrying.')


def register_collection(new, assets, share, links, catalog):
    """Rebuild desktop loops with final paths, never staging or cache paths."""
    library = new / 'wallpapers'
    if not library.is_dir():
        return
    destination = assets / 'wallpapers'
    links[share / 'backgrounds/RTD Collections'] = destination
    links[share / 'wallpapers/RTD Collections'] = destination

    for category in sorted(library.iterdir()):
        paths = [destination / category.name / p.name for p in gallery.pictures(category)]
        catalog.extend(paths)
        if len(paths) > 1:
            animation = category / ('RTD ' + category.name + ' Slideshow.xml')
            animation.write_bytes(gallery.slideshow_xml(paths, 900, 5))
            catalog.append(destination / category.name / animation.name)


def prepare(root, new, revision, managed, *, expanded=None):
    """Build the complete asset tree privately and describe final destinations."""
    base = root / 'opt/rtd'
    live = base / 'themes'
    assets = live / 'assets'
    studio = live / 'modules/Theme-Studio'
    check = SOURCE / 'modules/Theme-Studio'
    require(os.access(check / 'rtd-theme-studio', os.X_OK) and (check / 'studio.py').is_file()
            and (check / 'Media_files/rtd-theme-studio.svg').is_file(), 'Missing Theme Studio Plus!')
    wallpapers = live / 'wallpaper'
    # Core publishes these files from a side directory with individual hashes.
    # Standalone uses its private checkout, never the active installation.
    media_root = expanded or new.parent
    media = theme_archives.expand_media(SOURCE, media_root)
    display = gallery.display_size()
    manifest = gallery.renderer.catalog(SOURCE)
    share = root / 'usr/share'
    catalog = root / CATALOG
    desktop = share / 'applications/rtd-theme-studio.desktop'
    files = {desktop: launcher(studio)}
    links = {share / 'backgrounds/RTD': wallpapers}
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
        known = (target, base / 'theme-assets/icons' / name)
        if os.path.lexists(destination) and not (destination.is_symlink() and destination.readlink() in known):
            destination = destination.with_name('RTD-' + name)
        links[destination] = target

    # Assets live in Core's verified tree; the public RTD names are expanded
    # media with independent hashes. Both are derived from the same catalog.
    prior = {}
    try:
        prior = json.loads((assets / 'receipt.json').read_text()).get('rendered', {})
    except (OSError, ValueError, AttributeError):
        # A missing/damaged cache must not prevent a managed repair. Live data
        # ownership is checked separately by Core or the standalone installer.
        pass
    targets, previous = {}, {}
    for key in manifest['images']:
        category, name = key.split('/')
        if category == 'RTD':
            targets[key] = media_root / 'wallpaper' / name
            old = wallpapers / name
        else:
            targets[key] = new / 'wallpapers' / key
            old = assets / 'wallpapers' / key
        if isinstance(prior, dict) and key in prior:
            previous[key] = (old, prior[key])
    # Redirected test roots must never provision the workstation.
    if root != Path('/'):
        import theme_requirements
        require(theme_requirements.available('pillow'), 'Install Pillow in the test environment to render wallpapers.')
    rendered = gallery.renderer.prepare(SOURCE, manifest['images'], display, targets,
                                        prior=previous, progress=True)
    backgrounds = {key.split('/')[1]: value['sha256'] for key, value in rendered.items()
                   if key.startswith('RTD/')}
    media.update({'wallpaper/' + name: digest for name, digest in backgrounds.items()})
    pictures = sorted(wallpapers / name for name in backgrounds)
    links.update({share / 'wallpapers' / p.name: p for p in pictures})
    catalog_pictures = pictures.copy()
    register_collection(new, assets, share, links, catalog_pictures)
    collection = dict(size=display, categories=manifest['categories'])
    files[catalog] = wallpaper_xml(catalog_pictures, catalog.parent)
    receipt = dict(installer='rtd-themes', collection=collection, revision=revision, managed=managed, icons=names,
                   sounds={'archive': sound_themes.ARCHIVE_SHA256,
                           'sets': len(sound_themes.FOLDERS), 'clips': clip_count},
                   rtd_wallpapers=dict(size=display), rendered=rendered,
                   wallpapers=[p.name for p in pictures])
    if not managed:  # Core records its own tree hash for managed installations.
        receipt['asset_sha256'] = asset_digest(new)
        receipt['expanded'] = media
        git_info = new.parent / '.git/info'
        if git_info.is_dir():
            with (git_info / 'exclude').open('a') as excludes:
                excludes.write('\n# RTD media verified by assets/receipt.json\n')
                excludes.writelines(f'/{name}\n' for name in media)
    (new / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return files, links


def asset_digest(assets):
    """Cover generated standalone data omitted from Git, including symlink targets."""
    result = hashlib.sha256()

    def fail(error):
        """Abort preparation with a diagnostic."""
        raise error

    for folder, dirs, files in os.walk(assets, onerror=fail):
        dirs.sort()

        for name in sorted(dirs + files):
            path = Path(folder) / name
            if path == assets / 'receipt.json':
                continue
            if path.is_symlink():
                value = 'link:' + os.readlink(path)
            elif path.is_dir():
                value = 'directory'
            else:
                require(path.is_file(), f'Unexpected asset: {path}')
                value = file_digest(path)
            result.update(json.dumps([str(path.relative_to(assets)), value]).encode())

    return result.hexdigest()


def read_assets(assets, managed):
    """Read the declared installation assets."""
    marker = assets / 'receipt.json'
    require(assets.is_dir() and not assets.is_symlink() and not marker.is_symlink() and marker.is_file(),
            f'Unrecognized assets at {assets}. Back them up before retrying.')
    old = json.loads(marker.read_text())
    require(old.get('installer') == 'rtd-themes' and old.get('managed') is managed,
            f'Unrelated installation at {assets}. Back it up before retrying.')
    return old


def verify_legacy(assets, old, new):
    """Old receipts lack a tree hash. Only migrate exact outputs, including icon aliases."""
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


def stage_managed(live, assets, plan, revision):
    """Prepare files for publication by Core."""
    root = live.parent.parent
    tree = plan.parent / 'tree'
    require(live == root / 'opt/rtd' and assets == tree / 'themes/assets'
            and plan.parent.parent == root / 'opt' and plan.parent.name.startswith('.rtd-build-')
            and assets.parent.resolve() == assets.parent and not os.path.lexists(assets),
            'Use RTD Setup and move unrelated themes/assets aside before retrying.')
    assets.parent.mkdir(exist_ok=True)
    files, links = prepare(root, assets, revision, True, expanded=plan.with_suffix('.expanded'))
    entries = {str(path.relative_to(root)): ['file', value] for path, value in files.items()}
    entries.update({str(path.relative_to(root)): ['link', str(value)] for path, value in links.items()})
    # Core has already verified and retired any receipted asset tree. Only
    # pre-receipt overlays can still be present in this disposable candidate.
    legacy = tree / 'theme-assets'
    if os.path.lexists(legacy):
        old = read_assets(legacy, True)
        verify_legacy(legacy, old, assets)
        prior = legacy_catalog_digest(root / CATALOG, live / 'themes/wallpaper', old.get('wallpapers'))
        if prior:
            entries[str(CATALOG)].append(prior)

        for path, target in links.items():
            if target.parent == live / 'themes/assets/icons':
                entries[str(path.relative_to(root))].append('link:' + str(live / 'theme-assets/icons' / target.name))

        shutil.rmtree(legacy)
    plan.write_text(json.dumps(entries))


def install(root, revision):
    """Install the selected assets into the target root."""
    base = root / 'opt/rtd'
    live, legacy = base / 'themes', base / 'theme-assets'
    assets = live / 'assets'

    for path in (base, live, assets, legacy):
        require(not path.is_symlink(), f'Refusing redirected path: {path}')

    base.mkdir(exist_ok=True)
    require(not (base / '.rtd-install.json').exists(), 'Use RTD Setup for a managed installation.')
    require(not (assets.exists() and legacy.exists()), 'Both asset directories exist; back them up before retrying.')
    current = legacy if legacy.exists() else assets
    previous = read_assets(current, False) if current.exists() else {}
    if previous:
        require(live.exists(), f'Missing standalone checkout for {current}. Back up the assets before retrying.')
    check_checkout(live, previous)
    if assets.exists():
        require(previous.get('asset_sha256') == asset_digest(assets),
                f'Local changes in {assets}. Back them up and restore the original assets before retrying.')
    stage = SOURCE.parent
    new = SOURCE / 'assets'
    files, links = prepare(root, new, revision, False)
    if legacy.exists():
        verify_legacy(legacy, previous, new)
    desktop = root / 'usr/share/applications/rtd-theme-studio.desktop'

    for path in files:
        require(not path.is_symlink() and (not path.exists() or
                ('X-RTD-Managed=true' if path == desktop else '<!-- RTD Themes -->') in path.read_text()),
                f'Refusing to overwrite {path}. Back it up and move it aside first.')

    for path, target in links.items():
        allowed = [target]
        if legacy.exists() and target.parent == assets / 'icons':
            allowed.append(legacy / 'icons' / target.name)
        require(not os.path.lexists(path) or (path.is_symlink() and path.readlink() in allowed),
                f'Local entry conflicts with RTD: {path}. Move it aside and retry.')

    for path in (*files, *links):
        require(path.parent.resolve() == path.parent, f'Redirected system directory: {path.parent}')

    # Prepare everything first. Keep replaced trees until registration succeeds.
    with ExitStack() as undo:

        for dst in (live, legacy):
            if dst.exists():
                old = stage / ('previous-' + dst.name)
                dst.rename(old)
                undo.callback(old.rename, dst)

        SOURCE.rename(live)
        undo.callback(live.rename, SOURCE)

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
            if path.is_symlink() and path.readlink() != target:
                old_target = path.readlink()
                path.unlink()
                undo.callback(path.symlink_to, old_target)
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
            require((SOURCE / gallery.INDEX).is_file(), 'Missing wallpaper manifest. Restore the checkout.')
            require(SOURCE.name == 'themes' and SOURCE.parent.name.startswith('.rtd-themes.')
                    and SOURCE.parent.parent == root / 'opt', 'Not a staged installer checkout.')
            with (root / 'opt/.rtd-themes.lock').open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    print("Another RTD Themes installation is running. Let it finish, then retry only if still needed.",
                          file=sys.stderr)
                    sys.exit(75)
                install(root, sys.argv[2])
    except theme_archives.MissingReader as error:
        print(error, file=sys.stderr)
        sys.exit(69)
    except (OSError, ValueError, RuntimeError, theme_archives.StudioError, ET.ParseError, subprocess.CalledProcessError) as error:
        sys.exit(f'RTD Themes: {error}')
