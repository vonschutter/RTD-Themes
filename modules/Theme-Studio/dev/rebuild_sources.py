#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  rebuild_sources.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Rebuild verified theme sources or index the offline wallpaper masters.
#:: Value:        Prepare verified local packs before publishing an offline installation.
#:: Usage:        Run from the checkout to replace the family archives and source manifest.
#:: Examples:     python3 modules/Theme-Studio/dev/rebuild_sources.py --jobs 2
#:: Dependencies: Python 3.10+ and curl; Pillow for offline wallpaper verification.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Rebuild verified theme sources or index the offline wallpaper masters.

Run python3 modules/Theme-Studio/dev/rebuild_sources.py --jobs 2 from a Themes checkout as a normal user.
Requires Python 3 and curl. Without prompting, downloads catalog revisions, replaces the matching
archives and updates sources.json; review those files before publishing.
Bundled families reuse existing packs and must not create another archive.
For wallpapers instead, run python3 modules/Theme-Studio/dev/rebuild_sources.py
--wallpapers with Pillow. This offline mode refreshes checksums for the existing
catalog. Add logical names and counts to the manifest before adding new artwork.
Neither mode needs sudo or changes installed desktop preferences.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import subprocess
import tarfile
import sys
import tempfile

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


def index_wallpapers():
    """Update approved originals without encoding the same photograph again."""
    from PIL import Image
    sys.path.insert(0, str(STUDIO))
    import wallpaper_render as renderer
    index = ROOT / renderer.INDEX
    data = renderer.catalog(ROOT)
    masters = ROOT / renderer.MASTERS
    known = {}
    for key, entry in data['images'].items():
        name = entry.get('source', key)
        if name not in known:
            path = masters / name
            if path.resolve() != path or not path.is_file():
                raise ValueError(f'Missing original: {name}')
            with Image.open(path, formats=('JPEG', 'PNG')) as image:
                if image.getexif() or {'comment', 'xmp', 'XML:com.adobe.xmp', 'photoshop'} & image.info.keys():
                    raise ValueError(f'Remove private image metadata before publishing {name}')
                image.load()
            known[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        entry['sha256'] = known[name]
    extra = {p.relative_to(masters).as_posix() for p in masters.rglob('*') if p.is_file()} - known.keys()
    if extra:
        raise ValueError(f'Add catalog entries and category counts before publishing: {sorted(extra)}')
    with tempfile.TemporaryDirectory(dir=index.parent) as tmp:
        staged = Path(tmp) / index.name
        staged.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        staged.replace(index)
    print(f"Verified {len(known)} masters for {len(data['images'])} wallpaper entries.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--wallpapers', action='store_true', help='verify masters and refresh their checksums')
    args = parser.parse_args()
    if args.wallpapers:
        index_wallpapers()
        raise SystemExit(0)
    with ProcessPoolExecutor(args.jobs) as pool:
        sources = (entry for entry in json.loads(CATALOG.read_text()) if entry['method'] != 'bundled')
        manifest = {'_documentation': SOURCE_NOTES, **dict(pool.map(pack, sources))}
    (STUDIO / 'sources.json').write_text(json.dumps(manifest, indent=2) + '\n')
