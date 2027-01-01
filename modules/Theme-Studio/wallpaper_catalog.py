#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  wallpaper_catalog.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Render GNOME wallpaper registrations and recognize older RTD output.
#:: Value:        Keep both installation modes on the same wallpaper registration format.
#:: Usage:        Call from the installer or supply image names on standard input.
#:: Examples:     echo '["sky.jpg"]' | python3 wallpaper_catalog.py /photos /registry
#:: Dependencies: Python 3.10+ and the standard library.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Render GNOME wallpaper registrations and recognize older RTD output.

Both install modes use wallpaper_xml(pictures, directory) to avoid duplicates
with the OEM catalog. During migration, compare the exact historical formats
before letting Core replace an unrecorded file. Python 3 standard library only.
No privileges, prompts or writes: the caller publishes the returned XML.
Older Core versions can also pipe a JSON list of image names on stdin:
echo '["sky.jpg"]' | python3 wallpaper_catalog.py /photos /registry
"""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def wallpaper_xml(pictures, directory, *, compact=False):
    """Skip images already registered by the older OEM setup; escape XML text."""
    legacy = directory / 'oem-backgrounds.xml'
    existing = set()
    if legacy.is_file():
        try:
            existing.update(e.text for e in ET.parse(legacy).iter('filename'))
        except ET.ParseError:
            print(f'Ignoring malformed {legacy}; leaving it unchanged.', file=sys.stderr)
    catalog = ET.Element('wallpapers')

    for photo in sorted(set(pictures)):
        if str(photo) in existing:
            continue
        entry = ET.SubElement(catalog, 'wallpaper')
        if not compact:
            entry.set('deleted', 'false')
        ET.SubElement(entry, 'name').text = photo.stem.replace('_', ' ')
        ET.SubElement(entry, 'filename').text = str(photo)
        ET.SubElement(entry, 'options').text = 'zoom'
        if not compact:
            ET.SubElement(entry, 'pcolor').text = '#000000'
            ET.SubElement(entry, 'scolor').text = '#000000'
            ET.SubElement(entry, 'shade_type').text = 'solid'

    if hasattr(ET, 'indent'):
        ET.indent(catalog)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">\n'
            '<!-- RTD Themes -->\n<!-- X-RTD-Managed=true -->\n' + ET.tostring(catalog, encoding='unicode') + '\n')


def legacy_catalog_digest(path, folder, names):
    """Match only byte-for-byte output from a pre-registration asset receipt."""
    if path.is_symlink() or not path.is_file() or not isinstance(names, list) or not names:
        return None
    if any(not isinstance(n, str) or Path(n).name != n or Path(n).suffix.lower() not in
           ('.jpg', '.jpeg', '.png') for n in names):
        return None
    pictures = [folder / name for name in names]
    original = path.read_bytes()

    for compact in (True, False):
        xml = wallpaper_xml(pictures, path.parent, compact=compact)
        if original == xml.replace('<!-- X-RTD-Managed=true -->\n', '', 1).encode('utf-8'):
            return hashlib.sha256(original).hexdigest()

    return None


if __name__ == '__main__':
    folder, registry = map(Path, sys.argv[1:])
    names = json.load(sys.stdin)
    if not names or any(Path(name).name != name or Path(name).suffix.lower() not in
                        ('.jpg', '.jpeg', '.png') for name in names):
        sys.exit('Expected the bundled RTD wallpaper filenames.')
    sys.stdout.buffer.write(wallpaper_xml([folder / name for name in names], registry).encode('utf-8'))
