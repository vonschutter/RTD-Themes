"""Describe the bundled wallpapers to GNOME without changing any user's settings.

Both installers publish this XML in /usr/share/gnome-background-properties.
The full installer passes names from its tracked assets on stdin, not an
unfiltered scan of a previously installed /opt tree. Filenames refer to the
final tree even while the installation is being prepared in a private stage.
"""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def wallpaper_xml(pictures, directory):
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
        entry = ET.SubElement(catalog, 'wallpaper', deleted='false')
        ET.SubElement(entry, 'name').text = photo.stem.replace('_', ' ')
        ET.SubElement(entry, 'filename').text = str(photo)
        ET.SubElement(entry, 'options').text = 'zoom'
        ET.SubElement(entry, 'pcolor').text = '#000000'
        ET.SubElement(entry, 'scolor').text = '#000000'
        ET.SubElement(entry, 'shade_type').text = 'solid'
    if hasattr(ET, 'indent'):
        ET.indent(catalog)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">\n'
            '<!-- RTD Themes -->\n' + ET.tostring(catalog, encoding='unicode') + '\n')


if __name__ == '__main__':
    folder, registry = map(Path, sys.argv[1:])
    names = json.load(sys.stdin)
    if not names or any(Path(name).name != name or Path(name).suffix.lower() not in
                        ('.jpg', '.jpeg', '.png') for name in names):
        sys.exit('Expected the bundled RTD wallpaper filenames.')
    sys.stdout.buffer.write(wallpaper_xml([folder / name for name in names], registry).encode('utf-8'))
