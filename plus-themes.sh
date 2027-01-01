#!/bin/bash
#::                         RTD THEMES // Linux
#:: Author(s):    SLS and the RTD team
#:: Version:      1.06
#:: Purpose:      Bootstrap Theme Studio Plus! or dispatch appearance and legacy asset tasks.
#:: Value:        Both modes install Studio and generated assets together in /opt/rtd/themes.
#:: Usage:        Install system-wide with consent. Open Studio without sudo.
#::               Reuse unchanged files from the installed tree and render offline masters locally.
#::               Managed installs use Setup from main and preserve the saved selection.
#::               If Setup is busy, wait for that run before requesting other changes.
#:: Examples:     bash plus-themes.sh --install
#::               bash plus-themes.sh --install --root /absolute/test-root (unattended, no sudo)
#::               bash plus-themes.sh --studio list os
#::               bash plus-themes.sh --gtk  (administrator; verified data only)
#::               --terminal installs shared fonts and Starship, then applies the
#::               reversible Bash prompt only as a non-root desktop user.
#::               Automatic desktop setup never installs a terminal prompt.
#:: Dependencies: Bash, Git, Python 3.10+, Fontconfig, an archive reader and
#::               modules/installer/install.py from main.
#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

# This part must work without a checkout or RTD Core. With curl | bash, $0 is
# bash and stdin contains the script, not a terminal or a file we can reopen.
theme::install_packages() {
        # Prepare missing packages for standalone installation.
        local manager answer need
        local -a packages=() command=()

        for manager in apt-get dnf yum zypper pacman; do
                if command -v "$manager" >/dev/null; then break; fi
        done

        case "$manager" in
                apt-get) command=(apt-get -y --no-remove install) ;;
                dnf|yum) command=("$manager" -y install) ;;
                zypper) command=(zypper --non-interactive install) ;;
                pacman) command=(pacman --needed --noconfirm -S) ;;
        esac

        for need in "$@"; do

                case "$need:$manager" in
                        git:*) packages+=(git) ;;
                        python:pacman) packages+=(python) ;;
                        python:*) packages+=(python3) ;;
                esac

        done

        echo "RTD Themes needs these system packages: ${packages[*]}" >&2
        if [[ -n $root ]] || ! command -v "$manager" >/dev/null; then
                echo "Cannot install packages here. Check the system dependencies and retry --install." >&2
                return 1
        fi
        if ! read -r -p 'Install them and continue? [y/N] ' answer </dev/tty || [[ ! $answer =~ ^([Yy]|[Yy][Ee][Ss])$ ]]; then
                echo "Installation cancelled. Retry --install from an interactive terminal." >&2
                return 1
        fi
        if [[ $manager == apt-get ]]; then apt-get update; fi
        "${command[@]}" </dev/tty
        hash -r
}

theme::install() (
        # Stage the requested Themes installation in a private subshell.
        set -eu
        umask 022
        local root='' checkout revision
        local -a missing=()
        if (( $# )); then
                if [[ $# != 2 || $1 != --root || $2 != /* || $(realpath -m -- "$2") == / ]]; then
                        echo "Usage: plus-themes.sh --install [--root /absolute/test-directory]" >&2
                        exit 2
                fi
                root=$(realpath -m -- "$2")
        elif (( EUID != 0 )); then
                echo "RTD Themes needs administrator access to install Theme Studio Plus!, icons and wallpapers for all users." >&2
                command -v sudo >/dev/null || { echo "Run the installer as root or with sudo." >&2; exit 1; }
                # Pass only the complete bootstrap functions, never unread pipe input.
                exec sudo -H /bin/bash -c "$(declare -f theme::install_packages theme::install); theme::install"
        fi
        if (( EUID == 0 )); then export PATH=/usr/sbin:/usr/bin:/sbin:/bin; fi
        [[ ! -L $root/opt && ! -L $root/opt/rtd ]] || { echo "Refusing a redirected installation." >&2; exit 1; }
        git --version >/dev/null 2>&1 || missing+=(git)
        python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 10))' || missing+=(python)
        if (( ${#missing[@]} )); then
                theme::install_packages "${missing[@]}"
                git --version >/dev/null && python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 10))' || {
                        echo "Check Git and Python 3.10+ and retry --install." >&2
                        exit 1
                }
        fi

        mkdir -p -- "$root/opt"
        # This function runs in a subshell. Keep the staging path in that
        # shell: errexit can unwind function locals before running EXIT.
        stage=$(mktemp -d "$root/opt/.rtd-themes.XXXXXXXX")
        trap 'rm -rf -- "$stage"' EXIT
        local base=$root/opt/rtd repo=RTD-Themes components=core,desktop,themes
        local -a target=() options=(--filter=blob:none --no-checkout)
        checkout=$stage/themes
        if [[ -f $base/.rtd-install.json ]]; then
                # The installed Setup may predate selective wallpaper downloads.
                # Fetch the current transaction owner, not another copy of Themes.
                repo=RTD-Setup
                checkout=$stage/setup
                options=()
                if [[ -s $base/.rtd-components ]]; then
                        components=$(<"$base/.rtd-components")
                        [[ ,$components, == *,themes,* ]] || components+=,themes
                fi
                if [[ -n $root ]]; then target=(--root "$root"); fi
        fi

        # Streams and log files need the same plain text as earlier installers.
        if [[ -t 1 && -n ${TERM:-} && $TERM != dumb && -z ${NO_COLOR:-} ]]; then
                printf '\033[1;36m↓\033[0m Downloading %s from main...\n' "$repo"
        else
                printf 'Downloading %s from main...\n' "$repo"
        fi
        export GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=''
        git -c credential.helper= -c transfer.fsckObjects=true clone "${options[@]}" --depth 1 --no-local \
                --single-branch --no-tags --branch main -- "https://github.com/vonschutter/$repo.git" "$checkout"
        revision=$(git -C "$checkout" rev-parse --verify 'refs/remotes/origin/main^{commit}')
        [[ $(git -C "$checkout" rev-parse HEAD) == "$revision" ]] || { echo "Invalid main checkout." >&2; exit 1; }
        if [[ $repo == RTD-Setup ]]; then
                [[ -f $checkout/rtd-me.sh.cmd && ! -L $checkout/rtd-me.sh.cmd ]] &&
                        grep -q '^core_rev=' "$checkout/rtd-me.sh.cmd" &&
                        git -C "$checkout" diff-index --quiet "$revision" -- || {
                        echo "Invalid RTD Setup checkout. No update was started." >&2
                        exit 1
                }
                # Keep the stage until Setup returns, then run the cleanup trap.
                bash "$checkout/rtd-me.sh.cmd" --components "$components" --update "${target[@]}"
                exit $?
        fi
        # Load the checkout phase first, before requesting the full payload.
        git -c credential.helper= -C "$checkout" sparse-checkout set --no-cone '/modules/installer/install.py'
        git -c credential.helper= -C "$checkout" read-tree -mu HEAD
        git -C "$checkout" diff-index --quiet "$revision" --
        [[ -f $checkout/modules/installer/install.py && ! -L $checkout/modules/installer/install.py ]] || exit 1
        python3 -I -B "$checkout/modules/installer/install.py" --checkout "$base/themes" standalone
        python3 -I -B "$checkout/modules/installer/install.py" "${root:-/}" "$revision"
)

if [[ -z ${BASH_SOURCE[0]:-} && ! -t 0 ]]; then
        if (( $# == 0 )); then set -- --install; fi

        case "$1" in
                --install|-h|--help) ;;
                *) echo "Use --install with streamed input; other operations need a checkout." >&2; exit 2 ;;
        esac

fi
if [[ ${1:-} == --install ]]; then
        # Drain only after Bash has parsed the complete install dispatch.
        if [[ -z ${BASH_SOURCE[0]:-} && ! -t 0 ]]; then cat >/dev/null; fi
        shift
        theme::install "$@" </dev/null
        exit $?
fi

# User-facing theme operations must never pass through the global installer.
if (( $# == 0 && EUID != 0 )) && [[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]]; then
        set -- --studio
fi

case "${1:-}" in
        -h|--help)
                cat <<'HELP'
RTD Plus! — local desktop themes
  --studio        Open Theme Studio Plus! (default for desktop users)
  --install-plasma  Install bundled Plasma themes for this account
Administrator options:
  --install       Install Theme Studio Plus!, all icon packs and wallpapers from main
  --terminal      Install shared Nerd Fonts and Starship; apply your Bash prompt unless root
                  (also --term, --bash)
  --gtk, --kde, --icons, --fonts, --wallpaper, --all
HELP
                exit 0 ;;
        --install-plasma) set -- --studio install-plasma "${@:2}" ;&
        --studio)
                here=$(dirname "$(readlink -f -- "${BASH_SOURCE[0]}")")
                modules="$here/modules"
                if (( EUID == 0 )); then
                        echo "Run Theme Studio Plus! as your desktop user, without sudo." >&2
                        exit 1
                fi
                shift
                exec "$modules/Theme-Studio/rtd-theme-studio" "$@"
        ;;
        ""|--gtk|--gnome|--kde|--plasma|--all|--icons|--icon|--fonts|--font|--bash|--term|--terminal|--wallpaper|--backgrounds|--images) ;;
        *) echo "Unknown option: $1. Run with --help for available options." >&2; exit 2 ;;
esac

# Administrator operations use an explicit list, never scripts found in archives.
# A failed step stops the sequence before dependent actions (fonts before Starship).
if (( $# > 1 )); then
        echo "Choose one operation. Run with --help for usage." >&2
        exit 2
fi
here=$(dirname "$(readlink -f -- "${BASH_SOURCE[0]}")")
studio="$here/modules/Theme-Studio"

case "${1:-}" in
        --gtk|--gnome) tasks=(gtk) ;;
        --kde|--plasma) tasks=(kde) ;;
        --icons|--icon) tasks=(icons) ;;
        --wallpaper|--backgrounds|--images) tasks=(wallpaper) ;;
        --fonts|--font) tasks=(fonts) ;;
        --bash|--term|--terminal) tasks=(fonts starship) ;;
        --all) tasks=(kde gtk icons wallpaper fonts starship) ;;
        "") # Unattended OEM desktop preparation must not change a user's prompt.
                tasks=(icons wallpaper fonts)
                if pgrep -x plasmashell >/dev/null; then tasks+=(kde)
                elif pgrep -x gnome-shell >/dev/null; then tasks+=(gtk)
                fi ;;
esac

admin=()
if (( EUID != 0 )); then
        echo "Administrator access is required for shared assets: ${tasks[*]}." >&2
        command -v sudo >/dev/null || { echo "Ask an administrator to install these assets." >&2; exit 1; }
        admin=(sudo -H --)
fi
"${admin[@]}" env PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin \
        python3 -E -s -B "$studio/theme_archives.py" "${tasks[@]}" || exit $?

case "${1:-}" in
        --terminal|--term|--bash|--all)
                if (( EUID == 0 )); then
                        echo "Shared fonts and Starship are ready. Run rtd-theme-studio apply-terminal --shell bash --prompt titus-rounded as your desktop user."
                else
                        exec "$studio/rtd-theme-studio" apply-terminal --shell bash --prompt titus-rounded
                fi ;;
esac
