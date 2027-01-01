"""Rebuild verified family archives in payload/gtk/ and payload/icon/ for offline installation.

Run python3 modules/Theme-Studio/dev/rebuild_sources.py --jobs 2 from a Themes checkout as a normal user.
Requires Python 3 and curl. Without prompting, downloads catalog revisions, replaces the matching
archives and updates sources.json; review those files before publishing.
Bundled families reuse existing packs and must not create another archive.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import subprocess
import tarfile
import tempfile

STUDIO = Path(__file__).resolve().parents[1]
ROOT = STUDIO.parents[1]
CATALOG = STUDIO / 'catalog.json'


def keep(path, entry):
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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        sources = (entry for entry in json.loads(CATALOG.read_text()) if entry['method'] != 'bundled')
        manifest = dict(pool.map(pack, sources))
    (STUDIO / 'sources.json').write_text(json.dumps(manifest, indent=2) + '\n')
