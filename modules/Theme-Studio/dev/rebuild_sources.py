#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  rebuild_sources.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Rebuild verified theme sources or screen-matched RTD wallpaper archives.
#:: Value:        Prepare verified local packs before publishing an offline installation.
#:: Usage:        Run from the checkout to replace the family archives and source manifest.
#:: Examples:     python3 modules/Theme-Studio/dev/rebuild_sources.py --jobs 2
#:: Dependencies: Python 3.10+ and curl; ImageMagick 7 and 7-Zip for wallpaper variants.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Rebuild verified theme sources or screen-matched RTD wallpaper archives.

Run python3 modules/Theme-Studio/dev/rebuild_sources.py --jobs 2 from a Themes checkout as a normal user.
Requires Python 3 and curl. Without prompting, downloads catalog revisions, replaces the matching
archives and updates sources.json; review those files before publishing.
Bundled families reuse existing packs and must not create another archive.
For wallpapers instead, run python3 modules/Theme-Studio/dev/rebuild_sources.py
--wallpapers /path/to/RTD.zip --jobs 4 with ImageMagick 7 and 7-Zip. This
offline mode replaces only the RTD.7z variants and their manifest records.
Neither mode needs sudo or changes installed desktop preferences.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

STUDIO = Path(__file__).resolve().parents[1]
ROOT = STUDIO.parents[1]
CATALOG = STUDIO / 'catalog.json'
SOURCE_NOTES = {
    'purpose': 'Match each buildable theme or icon family to its verified offline source archive.',
    'used_by': 'studio.py uses family_source() to look up a selection by its catalog.json ID.',
    'how_it_works': 'The repository and revision must match the catalog. Studio verifies the local .tar.xz against sha256 before extracting it.',
    'example': 'orchis describes payload/gtk/orchis.tar.xz. Icon archives live under payload/icon/. Bundled styles use packs.json instead.',
    'maintenance': 'Generated with the archives. From the Themes checkout run python3 modules/Theme-Studio/dev/rebuild_sources.py --jobs 2 and review both outputs.',
}


def keep(path, entry):
    """Select archive members needed for the offline family."""
    # Exclude unrelated icon collections bundled with GTK sources, just as
    # Studio does. Keep the actual source trees, profiles and upstream notices.
    parts = path.parts[1:]
    if not parts:
        return True
    if entry['kind'] == 'theme' and parts[0].lower() == 'icons':
        return False
    if parts[0] in ('docs', 'preview', 'wallpaper', '.github'):
        return False
    if entry.get('build_dir') == 'themes' and parts[0] == 'extra':
        return False
    if parts[0] == 'release' and path.name.endswith(('.tar.xz', '.tar.gz', '.zip')):
        return False
    return not (len(parts) == 1 and path.suffix.lower() in ('.png', '.jpg', '.mp4'))


def pack(entry):
    """Build one family archive and record its digest."""
    name = entry['id']
    repo, revision = entry['repository'], entry['revision']
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        download = Path(tmp) / 'source.tar.gz'
        subprocess.run(['curl', '-fsSL', '--retry', '3', '--max-filesize', str(250 * 1024**2),
                        '-o', download, f'https://codeload.github.com/{repo}/tar.gz/{revision}'], check=True)
        target = Path(tmp) / (name + '.tar.xz')
        with tarfile.open(download, 'r|gz') as src, tarfile.open(target, 'w:xz', preset=5) as out:

            for member in src:
                path = PurePosixPath(member.name)
                if not path.parts[0].endswith('-' + revision) or '..' in path.parts:
                    raise ValueError(f'Unexpected source path: {path}')
                if not keep(path, entry):
                    continue
                if member.issym():

                    for prefix, relative in entry.get('link_prefixes', {}).items():
                        if member.linkname.startswith(prefix):
                            dest = path.parts[0] + '/' + relative + member.linkname[len(prefix):]
                            member.linkname = posixpath.relpath(dest, str(path.parent))

                    if member.linkname.startswith('/'):
                        raise ValueError(f'Unmapped external link: {path}')
                member.pax_headers = {}
                member.mtime = 0
                out.addfile(member, src.extractfile(member) if member.isfile() else None)

        checksum = hashlib.sha256(target.read_bytes()).hexdigest()
        directory = 'gtk' if entry['kind'] == 'theme' else 'icon'
        target.replace(ROOT / 'payload' / directory / target.name)
        print(name, checksum, flush=True)
        return name, {'repository': repo, 'revision': revision, 'sha256': checksum}


# RTD backgrounds are built from the original lossless archive of source files,
# never by repeatedly transcoding an already prepared display size.
RTD_SOURCE = '79596e4cfc990d1a70a74b29d5c36b4e3018405c0eb3cfc7e64362067f47329c'


def wallpaper(job):
    """Fit the screen without stretching, enlarging originals, or cropping away the subject."""
    source, destination, width, height = job
    target = destination / source.name
    if source.name.startswith('Ubuntu-calendar-'):
        # The Ubuntu collection already supplies these in every size. Keep the
        # original bytes for legacy file URIs and standalone wallpaper-only use.
        shutil.copyfile(source, target)
    else:
        dimensions = subprocess.check_output(
            ['magick', 'identify', '-ping', '-format', '%w %h', source], text=True)
        w, h = map(int, dimensions.split())
        scale = min(1, w / width, h / height)
        target_width, target_height = round(width * scale), round(height * scale)
        size = extent = f'{target_width}x{target_height}'
        gravity = 'Center'
        if 'Steampunk_Lady.' in source.name:
            gravity = 'NorthWest'
        elif any(tag in source.name for tag in ('Steampunk_Scientist', 'Bel_Epoque', '_025.jpg')):
            gravity = 'West'
        elif any(tag in source.name for tag in ('Dorothea', 'Ladyhawk', 'Winter_Suit', 'Steampunk_queen',
                                                'Love_Fantasy', 'Steampunk_Anime', 'Steampunk_boss')):
            gravity = 'North'
        elif source.stem.endswith('_012'):
            # The caption is centered at 44% of the width, near the bottom.
            gravity = 'South'
            if target_width * h < target_height * w:
                gravity = 'NorthWest'
                left = max(0, round(.44 * target_height * w / h - target_width / 2))
                extent += f'+{left}+0'
        elif source.stem.endswith('_015') or source.name == 'Redmond.png':
            gravity = 'East'
        if width / height > 3:
            # At 32:9 a centered strip can cut through faces or foreground details.

            for tag, top in (('Steampunk_mom', .17), ('Bel_Epoque', .07), ('_015.jpg', .14),
                             ('Anime_3.jpg', .53), ('Anime_9.jpg', .08), ('Anime_5.jpg', .18)):
                if tag in source.name:
                    gravity = 'NorthWest'
                    extent += f'+0+{round(top * h * target_width / w)}'
                    break

        options = (['-define', 'png:compression-level=9', '-define', 'png:exclude-chunks=date,time']
                   if source.suffix == '.png' else
                   ['-sampling-factor', '4:2:0', '-quality', '84', '-interlace', 'Plane',
                    '-define', 'jpeg:optimize-coding=true'])
        subprocess.run(['magick', '-limit', 'thread', '1', source, '-auto-orient', '-strip',
                        '-filter', 'Lanczos', '-resize', size + '^', '-gravity', gravity,
                        '-extent', extent, '-alpha', 'off', '-depth', '8', *options, target], check=True)
        if size == f'{w}x{h}' and target.stat().st_size >= source.stat().st_size:
            shutil.copyfile(source, target)
    return target.name, hashlib.sha256(target.read_bytes()).hexdigest()


def pack_wallpapers(originals, jobs):
    """Prepare one independent Ultra pack per supported screen, then publish the index last."""
    if hashlib.sha256(originals.read_bytes()).hexdigest() != RTD_SOURCE:
        raise ValueError('Expected the original RTD wallpaper ZIP; refusing an unknown source.')
    directory = ROOT / 'payload/wallpaper'
    index = directory / 'manifest.json'
    manifest = json.loads(index.read_text())
    records = {}
    with tempfile.TemporaryDirectory(dir=ROOT.parent) as temp, ProcessPoolExecutor(jobs) as pool:
        work = Path(temp)
        with zipfile.ZipFile(originals) as bundle:
            bundle.extractall(work / 'source')
        sources = sorted((work / 'source').iterdir())
        sizes = dict.fromkeys([*manifest['packs'], *manifest.get('rtd', {}).get('variants', {})])

        for size in sizes:
            width, height = map(int, size.split('x'))
            folder = work / size
            target = folder / 'RTD'
            target.mkdir(parents=True)
            images = dict(pool.map(wallpaper, ((p, target, width, height) for p in sources)))
            archive = folder / 'RTD.7z'
            subprocess.run(['7z', 'a', '-t7z', '-mx=9', '-m0=LZMA2', '-md=64m', '-mmt=2',
                            '-ms=on', '-mtm=off', '-mtc=off', '-mta=off', archive, 'RTD'],
                           cwd=folder, stdout=subprocess.DEVNULL, check=True)
            if archive.stat().st_size > 96 * 1024**2:
                raise ValueError(f'{size} exceeds the installer download limit.')
            records[size] = dict(sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                                 images_sha256=hashlib.sha256(json.dumps(images, sort_keys=True).encode()).hexdigest())
            print(size, len(images), archive.stat().st_size, flush=True)

        manifest['rtd'] = dict(count=len(sources), variants=records)

        for size in records:
            dest = directory / 'variants' / size
            dest.mkdir(exist_ok=True)
            (work / size / 'RTD.7z').replace(dest / 'RTD.7z')

        staged = work / 'manifest.json'
        staged.write_text(json.dumps(manifest, indent=2) + '\n')
        staged.replace(index)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--wallpapers', type=Path, help='build RTD display packs from the original ZIP')
    args = parser.parse_args()
    if args.wallpapers:
        pack_wallpapers(args.wallpapers, args.jobs)
        raise SystemExit(0)
    with ProcessPoolExecutor(args.jobs) as pool:
        sources = (entry for entry in json.loads(CATALOG.read_text()) if entry['method'] != 'bundled')
        manifest = {'_documentation': SOURCE_NOTES, **dict(pool.map(pack, sources))}
    (STUDIO / 'sources.json').write_text(json.dumps(manifest, indent=2) + '\n')
