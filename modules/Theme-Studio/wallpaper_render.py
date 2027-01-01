"""Fit verified local wallpaper masters to a physical display without distortion.

Called by the Themes installer in private staging and by Studio for personal
monitor changes. For example, RTD_WALLPAPER_SIZE=1920x1200 bash plus-themes.sh
--install --root /absolute/test-root exercises the renderer without privileges.
Requires Python 3.10+ and Pillow with JPEG and PNG support. Live installs
preflight this dependency. A checkout can request package repair through the
normal consent flow. Rendering itself is offline, including unattended runs.
Only derived files are replaced; the masters are read-only.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

from studio import StudioError, file_digest, read_json

INDEX = Path('payload/wallpaper/manifest.json')
MASTERS = INDEX.parent / 'masters'
SIZE = re.compile(r'([1-9][0-9]{2,4})x([1-9][0-9]{2,4})')
# Bump for changes to rendering semantics. Source changes invalidate only that picture.
VERSION = 1


def dimensions(size):
    """Bound allocations even when display detection is explicitly overridden."""
    match = SIZE.fullmatch(size)
    if not match:
        raise StudioError(f'Invalid wallpaper dimensions: {size}')
    w, h = map(int, match.groups())
    if max(w, h) > 16384 or w * h > 34_000_000:
        raise StudioError(f'Unsupported wallpaper size: {size}. Set RTD_WALLPAPER_SIZE to a smaller mode.')
    return w, h


def valid_name(name):
    """Both the logical path and its optional source must stay inside one category."""
    return (isinstance(name, str) and len(Path(name).parts) == 2 and not Path(name).is_absolute()
            and name == Path(name).as_posix() and '..' not in Path(name).parts
            and not any(c in name for c in '\\*?[]\r\n\0') and Path(name).suffix in ('.jpg', '.jpeg', '.png'))


def catalog(root):
    """Validate all mappings before they become file paths, including shared originals."""
    data = read_json(root / INDEX, {})
    if not isinstance(data, dict) or data.get('version') != 2 or not isinstance(data.get('images'), dict):
        raise StudioError('Missing or invalid wallpaper catalog. Repair RTD Themes.')
    counts = {}
    for key, entry in data['images'].items():
        if not valid_name(key) or not isinstance(entry, dict) or not valid_name(entry.get('source', key)):
            raise StudioError(f'Invalid wallpaper path: {key}')
        point = entry.get('focus', [.5, .5])
        if (not re.fullmatch('[a-f0-9]{64}', str(entry.get('sha256', '')))
                or not isinstance(point, list) or len(point) != 2
                or not all(isinstance(n, (int, float)) and 0 <= n <= 1 for n in point)):
            raise StudioError(f'Invalid wallpaper metadata: {key}')
        category = key.split('/')[0]
        counts[category] = counts.get(category, 0) + 1
    if (not counts.get('RTD') or not isinstance(data.get('rtd'), dict)
            or counts.pop('RTD') != data['rtd'].get('count') or counts != data.get('categories')):
        raise StudioError('Incomplete wallpaper catalog. Repair RTD Themes.')
    return data


def recipe(key, entry, size):
    """Fingerprint every input that can change the pixels or their interpretation."""
    return hashlib.sha256(json.dumps([VERSION, size, key, entry], sort_keys=True).encode()).hexdigest()


def fit(image, target, focus):
    """Crop around the subject, or use a soft backdrop for extreme crops/enlargement."""
    from PIL import Image, ImageFilter
    w, h = target
    x, y = image.size
    fill, contain = max(w / x, h / y), min(w / x, h / y)
    lanczos = getattr(Image, 'Resampling', Image).LANCZOS
    if contain / fill >= .65 and fill <= 1.5:
        # Center the subject, clamping the viewport to the original edges.
        cw, ch = min(x, w / fill), min(y, h / fill)
        left = min(x - cw, max(0, focus[0] * x - cw / 2))
        top = min(y - ch, max(0, focus[1] * y - ch / 2))
        return image.resize(target, lanczos, box=(left, top, left + cw, top + ch), reducing_gap=2)
    # The backdrop may stretch, but the foreground always retains its proportions.
    # Blur a small sample, not the full 4K framebuffer.
    scale = min(contain, 1.5)
    frame = (max(1, round(x * scale)), max(1, round(y * scale)))
    small = image.resize((max(1, w // 24), max(1, h // 24)), lanczos, reducing_gap=2)
    canvas = small.filter(ImageFilter.GaussianBlur(5)).resize(target)
    canvas.paste(image.resize(frame, lanczos, reducing_gap=2), ((w - frame[0]) // 2, (h - frame[1]) // 2))
    return canvas


def render(source, dest, target, focus):
    """Write a private candidate. Do not transcode an exact match."""
    from PIL import Image
    try:
        with Image.open(source, formats=('JPEG', 'PNG')) as image:
            fmt = 'PNG' if dest.suffix == '.png' else 'JPEG'
            if image.size == target and image.format == fmt:
                image.verify()
                shutil.copyfile(source, dest)
                return
            image.draft('RGB', target)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            output = fit(image, target, focus)
            options = {'quality': 89} if fmt == 'JPEG' else {'compress_level': 4}
            output.save(dest, format=fmt, icc_profile=image.info.get('icc_profile'), **options)
        with Image.open(dest) as check:
            if check.size != target or check.format != fmt:
                raise StudioError(f'Wrong wallpaper output size or format: {dest.name}')
            check.verify()
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise StudioError(f'Could not prepare {source.name}: {error}') from error


def prepare(root, images, size, destinations, *, prior=None, progress=False):
    """Stage selected names and return per-image input and output hashes for reuse.

    prior maps each logical name to (previous path, recorded recipe and digest).
    Neither a receipt alone nor the existence of an old file is proof of its content.
    """
    target = dimensions(size)
    masters = root / MASTERS
    previous = prior or {}
    pending = []
    results = {}
    for key, dest in destinations.items():
        entry = images[key]
        source = masters / entry.get('source', key)
        if (source.resolve() != source or not source.is_file() or file_digest(source) != entry['sha256']):
            raise StudioError(f'Missing or changed master: {source.name}. Repair RTD Themes.')
        token = recipe(key, entry, size)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if key in previous:
            old, record = previous[key]
            if (isinstance(record, dict) and record.get('recipe') == token and old.resolve() == old and old.is_file()
                    and file_digest(old) == record.get('sha256')):
                if old != dest:
                    shutil.copyfile(old, dest)
                results[key] = record
                continue
        pending.append((key, source, dest, token))
    if progress:
        print(f'Wallpapers · {size}: {len(results)} verified, {len(pending)} to render.', flush=True)
    if not pending:
        return results

    from theme_requirements import require
    require('pillow')

    def make(job):
        key, source, dest, token = job
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            candidate = Path(tmp) / dest.name
            render(source, candidate, target, images[key].get('focus', (.5, .5)))
            candidate.chmod(0o644)
            digest = file_digest(candidate)
            candidate.replace(dest)
        return key, {'recipe': token, 'sha256': digest}

    workers = 1 if target[0] * target[1] > 9_000_000 else min(2, os.cpu_count() or 1)
    with ThreadPoolExecutor(workers) as pool:
        for i, (key, record) in enumerate(pool.map(make, pending), 1):
            results[key] = record
            if progress and (i % 50 == 0 or i == len(pending)):
                print(f'Prepared {i}/{len(pending)} wallpapers at {size}.', flush=True)
    return results
