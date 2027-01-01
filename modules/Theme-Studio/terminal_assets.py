#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  terminal_assets.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Install fonts and Starship for Theme Studio without running archive scripts.
#:: Value:        Provision only the terminal assets the user requests.
#:: Usage:        Use through Theme Studio as the desktop user, not as root.
#:: Examples:     rtd-theme-studio
#:: Dependencies: Python 3.10+ and Theme Studio; graphical operations require a desktop session.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Install fonts and Starship for Theme Studio without running archive scripts.

Examples: rtd-theme-studio install-font bundled; rtd-theme-studio install-font hack.
Cache verified downloads by type under the account’s XDG cache.
plus-themes.sh --fonts and --terminal also use these archives for system-wide
assets as administrator; no privileged code writes shell startup files.
Uses Python 3, Fontconfig and a local archive reader or verified HTTPS downloads.
Microsoft Core Fonts requires interactive licence review and administrator
authorization; it is never installed silently in unattended mode.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request

from presets import HERE, ROOT
from studio import StudioError, run, file_digest, asset_cache, cache_copy
import theme_requirements as requirements

BUNDLED = {
    'fira-code': 'FiraCode', 'hack': 'Hack', 'jetbrains': 'JetBrainsMono', 'sauce': 'SauceCodePro',
    'droid': 'DroidSansM', 'liberation': 'LiterationMono', 'noto': 'NotoMono',
    'noto-sans': 'NotoSansM', 'dyslexic': 'OpenDyslexicM', 'ubuntu': 'UbuntuMono',
}
# The RTD Starship profile uses the original DroidSansM face. The Mono
# variant in the bulk install scales its Powerline glyphs differently.
LOCAL_FILES = {key: name + 'NerdFontMono-*' for key, name in BUNDLED.items()}
LOCAL_FILES['droid-regular'] = 'DroidSansMNerdFont-Regular.otf'
FONTS = json.loads((HERE / 'terminal_fonts.json').read_text())
# Only font IDs belong in the picker and download allowlist.
FONTS.pop('_documentation', None)
FAMILIES = {key: name + ' Nerd Font Mono' for key, name in BUNDLED.items()}
FAMILIES['droid-regular'] = 'DroidSansM Nerd Font'
FAMILIES.update({key: entry['family'] for key, entry in FONTS.items()})
FONT_ARCHIVE = ROOT / 'payload/font/oem-nerd-fonts-selection.7z'
FONT_SHA = '47dc79b98c5e7a34412d0e7b1e44eb5d5ff4fc4b6a8d0627589d11cbd2bfe977'
BASH_ARCHIVE = ROOT / 'payload/bash/starship-bash-theme.7z'
BASH_SHA = '6f6cf0127190b8e071d486c044c38e727798878ddcb9287eade913e536bf4c62'
STARSHIP = {
    'x86_64': 'e37c84a07c3ed34da273934c2474380ddac1f1c67a6593051e8a938b04e3e168',
    'aarch64': 'd75976c3c9dc52da148657e7615ac04f7aa93ae0c87e5c67cd938e252812bdb4',
}


def approve(message):
    """Ask before installing a terminal dependency."""
    if not requirements.confirm(message):
        raise requirements.Cancelled('Installation cancelled. Your terminal settings have not changed.')


def download(url, target, expected):
    """Fetch the selected terminal asset."""
    kind = 'bash' if target.name.endswith('.tar.gz') else 'font'
    cached = asset_cache(kind) / expected
    if (cached.is_file() and not cached.is_symlink() and cached.stat().st_size <= 16 * 1024**2
            and file_digest(cached) == expected):
        shutil.copyfile(cached, target)
        return
    with urllib.request.urlopen(url, timeout=60) as response:
        if not response.url.startswith('https://'):
            raise StudioError('Refusing an insecure download redirect.')
        data = response.read(16 * 1024**2 + 1)
    if hashlib.sha256(data).hexdigest() != expected:
        raise StudioError(f'Unexpected download for {target.name}. No unverified data will be installed.')
    target.write_bytes(data)
    cache_copy(target, cached)


def unpack(archive, sha, stage, patterns):
    """Extract a verified font or prompt archive."""
    # Filter this large solid archive when possible. The shared reader also
    # handles installations that have only libarchive/GnomeAutoar.
    if file_digest(archive) != sha:
        raise StudioError(f'Checksum mismatch for {archive.name}. Repair RTD before retrying.')

    for tool in ('7zz', '7z', '7za', '7zr'):
        if shutil.which(tool):
            dest = stage / tool
            try:
                run([tool, 'x', '-y', '-o' + str(dest), str(archive), *patterns])
                if (dest / archive.stem).is_dir():
                    return dest / archive.stem
            except StudioError:
                continue

    from theme_archives import extract
    return extract(archive, sha, stage)


def installed_fonts(mono=False):
    """List the fonts available to the desktop."""
    if not shutil.which('fc-list'):
        return set()
    rows = run(['fc-list', '-f', '%{family[0]}\\n', *([':spacing=100'] if mono else [])])
    return set(rows.splitlines())


def core_fonts():
    """Let the distribution display its own licence and authorization prompts."""
    if os.getenv('RTD_NONINTERACTIVE') == '1':
        raise StudioError('Microsoft Core Fonts requires interactive licence review. Retry without unattended mode.')
    if not requirements.system_tool('apt-get'):
        raise StudioError('Microsoft Core Fonts requires Debian/Ubuntu contrib or multiverse. '
                          'Cascadia Code and Cascadia Mono are available on all supported systems.')
    command = ['/usr/bin/sudo', '/usr/bin/apt-get', '--no-remove', 'install', 'ttf-mscorefonts-installer']
    if not requirements.system_tool('sudo'):
        raise StudioError('Microsoft Core Fonts needs sudo. Ask your administrator to install ttf-mscorefonts-installer.')
    if not sys.stdin.isatty() or hasattr(requirements.dialog, 'confirm'):
        # Use a foreground terminal for debconf. Never pre-accept the EULA.

        for terminal in (['ptyxis', '--standalone', '--'], ['gnome-terminal', '--wait', '--'],
                         ['tilix', '--new-process', '-e'], ['xterm', '-e']):
            if requirements.system_tool(terminal[0]):
                command = [requirements.system_tool(terminal[0]), *terminal[1:], *command]
                break
        else:
            requirements.require('xterm')
            command = [requirements.system_tool('xterm'), '-e', *command]

    approve('Install Microsoft Core Fonts (including Courier New, Arial and Times New Roman) system-wide '
            'using ttf-mscorefonts-installer? Review the package and licence prompts in the terminal.')
    if subprocess.run(command, check=False).returncode or not {'Courier New', 'Arial', 'Times New Roman'} <= installed_fonts():
        raise StudioError('Core Fonts not verified. Check contrib/multiverse, connectivity and the licence prompt. '
                          'Retry with rtd-theme-studio install-font microsoft-core in a terminal.')


def install_font(studio, key):
    """Install the chosen terminal font."""
    if os.geteuid() == 0:
        raise StudioError('Install fonts from your normal account.')
    if key not in (*FAMILIES, 'bundled', 'microsoft-core'):
        raise StudioError('Unknown terminal font.')
    requirements.require('fc-list')
    existing = installed_fonts()
    if key == 'microsoft-core':
        if not {'Courier New', 'Arial', 'Times New Roman'} <= existing:
            core_fonts()
        return 'Microsoft Core Fonts are available. Choose Courier New for terminal use.'
    wanted = list(BUNDLED) if key == 'bundled' else [key]
    missing = [k for k in wanted if FAMILIES[k] not in existing]
    if not missing:
        return 'Already installed: ' + (FAMILIES.get(key) or 'all bundled Nerd Fonts') + '.'
    local = [k for k in missing if k in LOCAL_FILES and FONT_ARCHIVE.is_file()]
    online = [k for k in missing if k not in local]
    if any(k not in FONTS for k in online):
        raise StudioError(f'Missing {FONT_ARCHIVE.name}. Restore the RTD font archive and retry.')
    source = 'the bundled RTD archive' if local else 'pinned font files on GitHub'
    approve('Install ' + ', '.join(FAMILIES[k] for k in missing) + f' from {source} for your account?')
    requirements.require('fc-cache', 'fc-scan')
    directory = studio.safe(studio.data / 'fonts')
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory, prefix='.rtd-build-') as tmp:
        stage = Path(tmp)
        if local:
            patterns = ['-ir!' + LOCAL_FILES[k] for k in local]
            root = unpack(FONT_ARCHIVE, FONT_SHA, stage, [*patterns, '-ir!*LICENSE*', '-ir!*OFL*'])
        prepared = []

        for k in missing:
            family = FAMILIES[k]
            target = directory / ('RTD-' + k)
            if target.is_symlink() or target.exists():
                raise StudioError(f'Will not overwrite {target}. Check its files and refresh Fontconfig.')
            fonts = stage / k
            fonts.mkdir()
            if k in local:

                for file in root.rglob(LOCAL_FILES[k]):
                    if file.suffix.lower() not in ('.otf', '.ttf') or file.is_symlink():
                        continue
                    shutil.copyfile(file, fonts / file.name)

                    for notice in file.parent.iterdir():
                        if notice.name.lower().startswith(('license', 'ofl')) and notice.is_file():
                            shutil.copyfile(notice, fonts / notice.name)

                if (root / 'LICENSE').is_file():
                    shutil.copyfile(root / 'LICENSE', fonts / 'Nerd-Fonts-LICENSE')
            else:
                entry = FONTS[k]

                for filename, digest in entry['files'].items():
                    download(entry['base'] + urllib.parse.quote(filename), fonts / filename, digest)

            files = list(fonts.glob('*.[ot]tf'))
            if not files or not any(family in run(['fc-scan', '-f', '%{family[0]}\\n', str(f)]).splitlines() for f in files):
                raise StudioError(f'Cannot verify the font family {family}.')
            prepared.append((fonts, target))

        published = []
        try:

            for fonts, target in prepared:
                fonts.rename(target)
                published.append(target)

            run(['fc-cache', '-f', *map(str, published)])
            unavailable = set(FAMILIES[k] for k in missing) - installed_fonts()
            if unavailable:
                raise StudioError('Fontconfig did not register: ' + ', '.join(sorted(unavailable)))
        except Exception:

            for target in published:
                shutil.rmtree(target)

            raise
    return 'Installed for your account: ' + ', '.join(FAMILIES[k] for k in missing) + '.'


def install_shared_fonts(destination):
    """Keep the original regular-width OEM selection, verify it with Fontconfig."""
    import theme_archives
    requirements.require('fc-cache', 'fc-list')
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        pack = theme_archives.extract(FONT_ARCHIVE, FONT_SHA, Path(tmp), install=False)
        faces = [p for p in (pack / 'patched-fonts').rglob('*NerdFont*')
                 if p.suffix.lower() in ('.otf', '.ttf')
                 and 'NerdFontMono' not in p.name and 'NerdFontPropo' not in p.name]
        sample = 'SauceCodeProNerdFont-Regular.ttf'
        if not any(p.name == sample for p in faces):
            raise StudioError('The bundled Nerd Fonts selection is incomplete.')

        for face in faces:
            theme_archives.publish_file(face, destination / face.name)

    run(['fc-cache', '-f', str(destination)])
    files = run(['fc-list', '-f', '%{file}\\n', 'SauceCodePro Nerd Font']).splitlines()
    if str(destination / sample) not in files:
        raise StudioError(f'Fontconfig did not register the installed fonts in {destination}.')


def install_shared_starship(destination):
    """Supply the binary only. Studio applies a prompt as the invoking desktop user."""
    import theme_archives
    if shutil.which('starship') and run(['starship', '--version']).startswith('starship '):
        return
    if platform.machine() != 'x86_64':
        requirements.require('starship')
        run(['starship', '--version'])
        return
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        pack = theme_archives.extract(BASH_ARCHIVE, BASH_SHA, Path(tmp), install=False)
        target = destination / 'starship'
        theme_archives.publish_file(pack / 'starship', target, mode=0o755)
        if not run([str(target), '--version']).startswith('starship '):
            raise StudioError(f'Starship verification failed: {target}')


def starship(studio):
    """Prepare the Starship executable for the current platform."""
    binary = studio.safe(studio.assets / 'terminal/bin/starship')

    for candidate in (shutil.which('starship'), binary):
        if candidate and os.access(candidate, os.X_OK):
            try:
                if run([str(candidate), '--version']).startswith('starship '):
                    return str(candidate)
            except StudioError:
                pass

    if binary.exists() or binary.is_symlink():
        raise StudioError(f'Cannot use the existing {binary}. Move it aside and retry.')
    arch = platform.machine()
    if arch not in STARSHIP:
        requirements.require('starship')
        run(['starship', '--version'])
        return shutil.which('starship')
    local = arch == 'x86_64' and BASH_ARCHIVE.is_file()
    source = 'the RTD bundle' if local else 'the verified GitHub release'
    approve(f'Install Starship from {source} for your account? No system shell files will be changed.')
    binary.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=binary.parent) as tmp:
        stage = Path(tmp)
        if local:
            candidate = unpack(BASH_ARCHIVE, BASH_SHA, stage, ['*/starship']) / 'starship'
        else:
            archive = stage / 'release.tar.gz'
            download(f'https://github.com/starship/starship/releases/download/v1.28.1/starship-{arch}-unknown-linux-musl.tar.gz',
                     archive, STARSHIP[arch])
            candidate = stage / 'starship'
            with tarfile.open(archive) as tar:
                member = tar.getmember('starship')
                if not member.isfile() or member.size > 64 * 1024**2:
                    raise StudioError('Invalid Starship archive.')
                candidate.write_bytes(tar.extractfile(member).read())
        candidate.chmod(0o755)
        if not run([str(candidate), '--version']).startswith('starship '):
            raise StudioError('Starship did not pass its version check.')
        candidate.rename(binary)
    return str(binary)
