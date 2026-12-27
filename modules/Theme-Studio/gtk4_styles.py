"""Generate user-priority GTK 4 styles without modifying installed themes."""
import hashlib
from pathlib import Path
import re
import tempfile

HERE = Path(__file__).resolve().parent / 'gtk4'
MARKER = '/* RTD Theme Studio */'
LEGACY = {'Windows-95', 'OS-2-Warp-4', 'Solaris-9', 'Windows-10-Dark'}


def unpack_resources(bundle, cache):
    """Libadwaita doesn't register gtk.gresource when loading user CSS."""
    from gi.repository import Gio, GLib

    target = cache / hashlib.sha256(bundle.read_bytes()).hexdigest()
    if target.is_dir():
        return target
    cache.mkdir(parents=True, exist_ok=True)
    total = 0

    def unpack(prefix, dest):
        nonlocal total
        for child in resources.enumerate_children(prefix, 0):
            name = child.removesuffix('/')
            if not name or name in ('.', '..') or '/' in name:
                raise ValueError('Invalid GTK resource name.')
            path = dest / name
            if child.endswith('/'):
                path.mkdir()
                unpack(prefix + child, path)
                continue
            key = prefix + child
            total += resources.get_info(key, 0).size
            if total > 128 * 2**20:
                raise ValueError('Theme resources exceed 128 MiB.')
            contents = resources.lookup_data(key, 0).get_data()
            if name.endswith('.css'):
                contents = contents.replace(b'resource:///', (target.as_uri() + '/').encode())
            path.write_bytes(contents)

    try:
        resources = Gio.Resource.load(str(bundle))
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            stage = Path(tmp) / 'resources'
            stage.mkdir()
            unpack('/', stage)
            stage.rename(target)
    except GLib.Error as error:
        raise ValueError(f'Could not load {bundle}: {error}') from error
    return target


def stylesheet(theme_dir, name, cache):
    source = theme_dir / name
    if not source.is_file():
        source = theme_dir / 'gtk.css'
    if theme_dir == HERE:
        return MARKER + '\n' + (HERE / 'legacy.css').read_text() + (HERE / 'luna.css').read_text()
    bundle = theme_dir / 'gtk.gresource'
    if bundle.is_file() and 'resource:///' in source.read_text():
        resources = unpack_resources(bundle, cache)
        text = source.read_text().replace('resource:///', resources.as_uri() + '/')
        return f'{MARKER}\n/* {source.as_uri()} */\n{text}\n'
    if theme_dir.parent.name in LEGACY:
        text = source.read_text()
        if '-UnityDecoration-' in text:
            # The legacy pack's GTK 4 ports still contain GTK 3-only properties.
            # Inline just these ports, retaining their original asset locations.
            text = re.sub(r'(?m)^\s*(?:-(?:Gtk|NaTrayApplet|UnityDecoration|gtk-outline-radius|treeview-)[\w-]*:|'
                          r'background-image: -gtk-gradient\()[^;]*;', '', text)
            text = text.replace('url("assets/', f'url("{theme_dir.as_uri()}/assets/')
            return f'{MARKER}\n/* {source.as_uri()} */\n{text}\n' + (HERE / 'legacy.css').read_text()
    return f'{MARKER}\n@import url("{source.as_uri()}");\n'
