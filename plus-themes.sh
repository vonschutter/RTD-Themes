#!/bin/bash
#::                         RTD THEMES // Linux
#:: Author(s):    SLS and the RTD team
#:: Version:      1.04
#:: Purpose:      Bootstrap Theme Studio Plus! or dispatch appearance and legacy asset tasks.
#:: Value:        Both modes install Studio and generated assets together in /opt/rtd/themes.
#:: Usage:        Install system-wide with consent. Open Studio without sudo.
#::               Stage only the closest wallpaper size, not the complete archive set.
#:: Examples:     bash plus-themes.sh --install
#::               bash plus-themes.sh --install --root /absolute/test-root (unattended, no sudo)
#::               bash plus-themes.sh --studio list os
#::               bash plus-themes.sh --gtk  (administrator; verified data only)
#::               Automatic desktop setup never installs a terminal prompt.
#:: Dependencies: Bash, Git, Python 3.10+ and modules/installer/install.py from main.
#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
PUBLICATION=$(basename "$0" .sh | cut -c 1-3 | tr '[:lower:]' '[:upper:]'); PUBLICATION="${PUBLICATION} Simple Global Theme Install"
VERSION="1.04"

# This part must work without a checkout or RTD Core. With curl | bash, $0 is
# bash and stdin contains the script, not a terminal or a file we can reopen.
theme::install_packages() {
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
    set -eu
    umask 022
    local root='' stage checkout revision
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
    if [[ -f $root/opt/rtd/.rtd-install.json ]]; then
        [[ -f $root/opt/rtd/rtd-me.sh.cmd && ! -L $root/opt/rtd/rtd-me.sh.cmd ]] || {
            echo "Restore the installed Setup script using RTD Setup --repair." >&2
            exit 1
        }
        # Never change assets behind the transaction owner's back.
        local base=$root/opt/rtd components=core,desktop,themes
        local -a target=()
        if [[ -s $base/.rtd-components ]]; then
            components=$(<"$base/.rtd-components")
            [[ ,$components, == *,themes,* ]] || components+=,themes
        fi
        if [[ -n $root ]]; then target=(--root "$root"); fi
        exec bash "$base/rtd-me.sh.cmd" --components "$components" --update "${target[@]}"
    fi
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
    stage=$(mktemp -d "$root/opt/.rtd-themes.XXXXXXXX")
    trap 'rm -rf -- "$stage"' EXIT
    checkout=$stage/themes
    echo "Downloading RTD Themes from main..."
    export GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=''
    git -c credential.helper= -c transfer.fsckObjects=true clone --filter=blob:none --sparse --depth 1 --no-local --single-branch --no-tags --branch main -- \
        https://github.com/vonschutter/RTD-Themes.git "$checkout"
    revision=$(git -C "$checkout" rev-parse --verify 'refs/remotes/origin/main^{commit}')
    [[ $(git -C "$checkout" rev-parse HEAD) == "$revision" ]] || { echo "Invalid main checkout." >&2; exit 1; }
    # Keep the standalone Git receipt but omit maintainer tools and tests.
    git -c credential.helper= -C "$checkout" sparse-checkout set --no-cone '/*' '!/AGENTS.md' '!**/tests/' \
        '!/modules/Theme-Studio/dev/' '!/modules/installer/install.json' '!/modules/installer/payloads/'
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
  --terminal      Install Nerd Fonts and the Starship Bash theme (also --term, --bash)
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

# Ensure administrative privileges.
[ "$UID" -eq 0 ] || { echo -e "This script needs administrative access..." ; exec sudo -E bash "$0" "$@" ; }

# Set key variables with defaults for when they are not defined in the environment
: "${_my_scriptdir="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"}"
: "${_scriptname="$( basename "${BASH_SOURCE[0]}" )"}"

# Override _TLA and _tla (comment out the 2 lines below to auto assign _TLA and _tla from script name)
_TLA=RTD
_tla=rtd

if [[ -z $_TLA ]] ; then 
: "${_TLA:="$(basename "$0" .sh | cut -c 1-3 | tr '[:lower:]' '[:upper:]'); _TLA=${_TLA})"}"
: "${_tla:="$(basename "$0" .sh | cut -c 1-3 | tr '[:upper:]' '[:lower:]')"}"
fi

# Determine a reasonable location to place logs:
: "${_LOG_DIR:="/var/log/${_tla:-"rtd"}"}" ; mkdir -p "${_LOG_DIR}"
: "${_CACHE_DIR:="/opt/${_tla:-rtd}/cache"}"

# Location of theme wallpapers
_WALLPAPER_DIR="/opt/${_tla:-rtd}/themes/wallpaper"
: "${_XDG_WALLPAPER_DIR:="/usr/share/wallpapers"}"

# Determine log file names for this session if not set
: "${_LOGFILE:="${_LOG_DIR}/$(date +%Y-%m-%d-%H-%M)-$(basename "$0")-setup.log"}" ; export _LOGFILE ; touch "${_LOGFILE}"

# Likely dependencies that may be needed for installing various themes:
export _potential_dependencies="7z sassc gettext make git"


#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::::::::::::::                                          ::::::::::::::::::::::
#::::::::::::::          Script Functions                ::::::::::::::::::::::
#::::::::::::::                                          ::::::::::::::::::::::
#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::





theme::help ()
{
	clear
	echo "	${PUBLICATION} ${VERSION}: ${FUNCNAME[0]}
	------------------------------------------------------------
	🔧           Linux Desktop Theme Install Script           🔧
	------------------------------------------------------------
	This script is used to install themes on a Linux system. It assumes that themes
	are placed in sub folders named wallpaper, gtk, kde, ico, and fon, directly in same folder as
	this script itself. In each of these folders individual themes for icons, gnome,
	plasma, and fonts are compressed in the 7z format. This format often results in
	half the files sizes compared to the zip format. Further, in each of these compressed
	archives a script called install.sh is expected. The install.sh file should do the job of
	copying the contents to the appropriate location.

	Syntax:
	${0} [ --wallpaper | --gtk | --kde | --font | --icon | --bash | --all | --help ]

	Where:
	--wallpaper    Install wallpapers
	--gtk          Install all Gnome themes
	--kde          Install all KDE Plasma themes
	--fonts        Install all additional fonts
	--icons        Install all additional icon themes
	--terminal     Install Nerd Fonts and the Starship Bash theme (--term, --bash)
	--all          Install everything
	--help         Display this help message

	If nothing is specified the script will try to detect the desktop session and
	install the appropriate themes.

	"
}



theme::run_command_in_gnome_user_session () {
	sudo -H -u "$SUDO_USER" DISPLAY="$DISPLAY" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u "$SUDO_USER")/bus" bash -c "$*"
}


theme::tmp_base ()
{
	local tmp_base="${RTD_THEME_TMPDIR:-${_CACHE_DIR}/theme-install-tmp}"

	if ! mkdir -p "$tmp_base"; then
		write_error "Unable to create theme temporary base: ${tmp_base}"
		return 1
	fi

	chmod 700 "$tmp_base" 2>/dev/null || true
	printf '%s\n' "$tmp_base"
}


theme::install_nerd_fonts() {
	local destination="$1"
	# The archive wrapper runs ./install.sh (fails on noexec staging) and
	# masks errors by refreshing /usr/share/fonts instead of the install path.
	# Keep the vendor's default selection of regular-width Nerd Font families.
	[[ -f patched-fonts/SourceCodePro/SauceCodeProNerdFont-Regular.ttf ]] &&
		install -d -m 0755 "$destination" &&
		find patched-fonts -type f -iname '*.[ot]tf' -name '*NerdFont*' \
			! -name '*NerdFontMono*' ! -name '*NerdFontPropo*' \
			-exec install -m 0644 -t "$destination" -- {} + &&
		fc-cache -f "$destination" &&
		fc-list -f '%{file}\n' 'SauceCodePro Nerd Font' |
			grep -Fx "$destination/SauceCodeProNerdFont-Regular.ttf" >/dev/null
}

theme::install_terminal() {
	# Starship's setup checks Fontconfig before selecting the terminal font.
	theme::add_global --font || return 1
	theme::add_global --bash
}

theme::add_global ()
{
	# An installed Studio already owns the system icon packs and backgrounds.
	# Legacy OEM extras may add GTK/KDE and terminal themes, not replace those assets.
	if [[ -f $_my_scriptdir/assets/receipt.json && ( $1 == --icon || $1 == --wallpaper ) ]]; then
		write_status "Using the registered Theme Studio Plus! assets."
		return 0
	fi
	case "${1}" in
			--gtk)
				local module="$_my_scriptdir/modules/Theme-Studio"
				python3 -E -s -B "$module/theme_archives.py" --gtk
			;;
			--bash | --font | --icon | --kde )
				local _tmp_base _tmp _archives dir_name
				if ! (
					cd "${_my_scriptdir}/${1/--/}" || { write_error "${1/--/} not found where expected"; exit 1; }
					write_status "Entering ${_my_scriptdir}/${1/--/} directory"

					if ! _tmp_base="$(theme::tmp_base)"; then
						exit 1
					fi

					if ! _tmp="$(mktemp -d "${_tmp_base}/${1/--/}.XXXXXX")"; then
						write_error "Unable to create temporary directory for ${1/--/} processing"
						exit 1
					fi
					trap '[[ -d "$_tmp" ]] && rm -rf "$_tmp"' EXIT
					export TMPDIR="${_tmp}"

					readarray -t _archives < <(find . -name '*.7z' -o -name '*.7z.001')
					write_status "Found ${#_archives[@]} archives in ${1/--/} folder"
					if [[ "$1" == --font && ! -f oem-nerd-fonts-selection.7z && ! -f oem-nerd-fonts-selection.7z.001 ]]; then
						write_error "The bundled Nerd Fonts archive is missing."
						exit 1
					fi

					for arch in "${_archives[@]}"; do
						local _archive_tmp

						# Extract only if it's a single .7z file or the first part of a multi-part archive
						write_status "Processing package archive: $arch"
						if ! _archive_tmp="$(mktemp -d "${_tmp}/archive.XXXXXX")"; then
							write_error "Unable to create temporary extraction directory for $arch"
							exit 1
						fi

						7z x "$arch" -aoa -o"${_archive_tmp}" || { write_error "An error occurred while trying to extract $arch"; rm -rf "$_archive_tmp"; exit 1; }

						# Remove leading './' if present due to `find` command usage
						arch=${arch#./}

						# set extracted folder name...
						if [[ "$arch" =~ \.7z\.001$ ]]; then
							dir_name="${arch%.7z.001}"
						elif [[ "$arch" =~ \.7z$ ]]; then
							dir_name="${arch%.7z}"
						else
							write_error "No matching extension for $arch"
							rm -rf "$_archive_tmp"
							continue
						fi

						# Enter and run the included installer
						pushd "${_archive_tmp}/${dir_name}" >/dev/null || { write_error "A problem was encountered when attempting to access the directory ${_archive_tmp}/${dir_name}"; rm -rf "$_archive_tmp"; exit 1; }

						if [[ "$1" == --font && "$dir_name" == oem-nerd-fonts-selection ]]; then
							theme::install_nerd_fonts /usr/local/share/fonts/NerdFonts || {
								write_error "Failed to install Nerd Fonts or register SauceCodePro with Fontconfig."
								exit 1
							}
						elif [[ "$1" == --icon && "$dir_name" == Chicago95-icons ]]; then
							# This is a data-only pack; it deliberately has no installer.
							install -d /usr/share/icons/Chicago95 &&
								cp -R Chicago95/. /usr/share/icons/Chicago95/ || exit 1
						elif [[ -f ./run.sh ]]; then
							write_status "Installing package contents: ${dir_name}"
							bash ./run.sh || { write_error "An error occurred while trying to run the run.sh"; popd >/dev/null; rm -rf "$_archive_tmp"; exit 1; }
						elif [[ -f ./install.sh ]]; then
							write_status "Installing package contents: ${dir_name}"
							bash ./install.sh || { write_error "An error occurred while trying to run the install.sh"; popd >/dev/null; rm -rf "$_archive_tmp"; exit 1; }
						elif [[ -f ./install ]]; then
							write_status "Installing package contents: ${dir_name}"
							bash ./install || { write_error "An error occurred while trying to run the install"; popd >/dev/null; rm -rf "$_archive_tmp"; exit 1; }
						else
							write_warning "No install.sh or run.sh found in ${dir_name}, skipping..."
							popd >/dev/null || true
							rm -rf "$_archive_tmp"
							return 1
						fi

						popd >/dev/null || { write_error "Failure to pop from directory ${dir_name}"; rm -rf "$_archive_tmp"; exit 1; }
						rm -rf "$_archive_tmp"
					done
				); then
					return 1
				fi
			;;
			--wallpaper )
				local _wall_dir="${_my_scriptdir}/${1/--/}"
				chmod 555 -R "${_wall_dir}"
				if  pgrep -f "gnome-shell" &>/dev/null ; then
					system::log_item "Registering GNOME wallpapers in: ${_WALLPAPER_DIR}"
					theme::register_wallpapers_for_gnome "${_WALLPAPER_DIR}" || return 1
					write_status "Setting Wallpaper: file://${_WALLPAPER_DIR}/RTD_Wallpapers_HQ_Public_Domain_024.jpg"
					theme::run_command_in_gnome_user_session "gsettings set org.gnome.desktop.background picture-uri file://${_WALLPAPER_DIR}/RTD_Wallpapers_HQ_Public_Domain_024.jpg"
					theme::run_command_in_gnome_user_session "gsettings set org.gnome.desktop.background picture-uri-dark file://${_WALLPAPER_DIR}/RTD_Wallpapers_HQ_Public_Domain_024.jpg"
				elif  pgrep -f "plasmashell" &>/dev/null ; then
					system::log_item "Registering Plasma wallpapers in: ${_XDG_WALLPAPER_DIR}/"
					theme::register_wallpapers_for_plasma "${_wall_dir}" "${_XDG_WALLPAPER_DIR}" || return 1
				else
					system::log_item "Unknown DE, registering wallpapers in: ${_XDG_WALLPAPER_DIR}/ and /usr/share/backgrounds/"
					theme::register_wallpapers_for_plasma "${_wall_dir}" "${_XDG_WALLPAPER_DIR}" || return 1
					theme::register_wallpapers_for_plasma "${_wall_dir}" "/usr/share/backgrounds" || return 1
				fi
			;;
		* )
			write_warning "Neither GTK or KDE themes were requested"
		;;
	esac
}


theme::register_wallpapers_for_gnome ()
{
	local _wallpaper_dir="$1"
	if [[ ! -d "$_wallpaper_dir" ]]; then
		write_error "Directory '$_wallpaper_dir' does not exist."
		return 1
	fi

	local xml_file="oem-backgrounds.xml"
	local dest_dir="/usr/share/gnome-background-properties"
	local dest_file="${dest_dir}/${xml_file}"
	local tmp_base tmp_xml tmp_new dest_existed=0

	if ! tmp_base="$(theme::tmp_base)"; then
		return 1
	fi

	if ! tmp_xml="$(TMPDIR="$tmp_base" mktemp)"; then
		write_error "Unable to allocate temporary file for wallpaper registration."
		return 1
	fi
	tmp_new="${tmp_xml}.new"
	local cleanup_cmd="rm -f \"$tmp_xml\" \"$tmp_new\""

	if [[ -f "$dest_file" ]]; then
		dest_existed=1
		cp "$dest_file" "$tmp_xml" || { write_error "Failed to copy existing wallpaper registry."; eval "$cleanup_cmd"; return 1; }
	else
		cat > "$tmp_xml" <<-EOF
	<?xml version="1.0" encoding="UTF-8"?>
	<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">
	<wallpapers>
	</wallpapers>
	EOF
	fi

	local -a entries_to_add=()
	local added=0 skipped=0
	shopt -s nullglob
	for i in "$_wallpaper_dir"/*.jpg "$_wallpaper_dir"/*.png; do
		[[ -f "$i" ]] || continue
		if grep -Fq "<filename>$i</filename>" "$tmp_xml" ||
            { [[ -r $dest_dir/rtd-themes.xml ]] && grep -Fq "<filename>$i</filename>" "$dest_dir/rtd-themes.xml"; }; then
			((skipped++))
			continue
		fi
		read -r -d '' entry <<-EOF || true
	<wallpaper>
	    <name>$(basename "$i")</name>
	    <filename>$i</filename>
	    <options>stretched</options>
	    <pcolor>#8f4a1c</pcolor>
	    <scolor>#8f4a1c</scolor>
	    <shade_type>solid</shade_type>
	</wallpaper>
	EOF
		entries_to_add+=("$entry")
		((added++))
	done
	shopt -u nullglob

	if (( added > 0 )); then
		local add_block
		add_block=$(printf "%s\n" "${entries_to_add[@]}")
		awk -v block="$add_block" '
			BEGIN { inserted=0 }
			/<\/wallpapers>/ && !inserted { print block; inserted=1 }
			{ print }
		' "$tmp_xml" > "$tmp_new" || { write_error "Failed to update wallpaper registry."; eval "$cleanup_cmd"; return 1; }
		mv "$tmp_new" "$tmp_xml"
		mkdir -p "$dest_dir"
		install -m 644 "$tmp_xml" "$dest_file" || { write_error "Unable to install updated wallpaper registry."; eval "$cleanup_cmd"; return 1; }
		write_status "Registered ${added} new GNOME wallpapers (${skipped} already present)."
	elif (( ! dest_existed )); then
		write_warning "No wallpapers found to register for GNOME."
	else
		write_status "No new GNOME wallpapers needed (${skipped} already present)."
	fi
	eval "$cleanup_cmd"
	return 0
}

theme::register_wallpapers_for_plasma () {
	local source_dir="$1"
	local target_dir="${2:-${_XDG_WALLPAPER_DIR:-/usr/share/wallpapers}}"

	if [[ ! -d "$source_dir" ]]; then
		write_error "Directory '$source_dir' does not exist."
		return 1
	fi

	mkdir -p "$target_dir"

	local added=0 skipped=0
	shopt -s nullglob
	for img in "$source_dir"/*.jpg "$source_dir"/*.png; do
		[[ -e "$img" ]] || continue
		local dest_path="${target_dir}/$(basename "$img")"
		if [[ -e "$dest_path" || -L "$dest_path" ]]; then
			if cmp -s "$img" "$dest_path" 2>/dev/null; then
				((skipped++))
				continue
			fi
		fi
		ln -sf "$img" "$dest_path"
		((added++))
	done
	shopt -u nullglob

	write_status "Linked ${added} wallpapers into ${target_dir} for Plasma (${skipped} already present)."
	return 0
}





write_host ()
{
	local _option
	local _text
	local color
	local reset

	_option=$1
	reset="$(tput sgr0 2>/dev/null || printf '\033[0m')"

	case ${_option} in
		--yellow ) color="$(tput bold 2>/dev/null; tput setaf 3 2>/dev/null)" ;;
		--darkyellow ) color="$(tput dim 2>/dev/null; tput setaf 3 2>/dev/null)" ;;
		--red ) color="$(tput bold 2>/dev/null; tput setaf 1 2>/dev/null)" ;;
		--darkred ) color="$(tput setaf 3 2>/dev/null)" ;;
		--endcolor ) color="$reset" ;;
		--green ) color="$(tput bold 2>/dev/null; tput setaf 2 2>/dev/null)" ;;
		--darkgreen ) color="$(tput dim 2>/dev/null; tput setaf 2 2>/dev/null)" ;;
		--blue ) color="$(tput bold 2>/dev/null; tput setaf 4 2>/dev/null)" ;;
		--darkblue ) color="$(tput dim 2>/dev/null; tput setaf 4 2>/dev/null)" ;;
		--cyan ) color="$(tput bold 2>/dev/null; tput setaf 6 2>/dev/null)" ;;
		--darkcyan ) color="$(tput dim 2>/dev/null; tput setaf 6 2>/dev/null)" ;;
		--gray ) color="$(tput dim 2>/dev/null; tput setaf 7 2>/dev/null)" ;;
		--purple ) color="$(tput bold 2>/dev/null; tput setaf 5 2>/dev/null)" ;;
		--darkpurple ) color="$(tput dim 2>/dev/null; tput setaf 5 2>/dev/null)" ;;
		*) _text="$1" ;;
	esac
	[[ -z "${_text}" ]] && _text="${color} 💻 $2 ${reset}"
	echo -e "${_text} "

	# Tell the logging function to log the message requested...
	system::log_item "🧩 💻 ${FUNCNAME[1]}: ${_text}"

}

theme::term::set_colors() {
  	local ecode="\033["
	yellow="${ecode}1;33m"
	endcolor="${ecode}0m"
	green="${ecode}1;32m"
	blue="${ecode}1;34m"
}

theme::write_error()
{
	local text=$1
	local reset

	if [[ "${TERMUITXT}" == "nocolor" ]]; then
		if [[ -n "${text}" ]]; then
			echo "🧩 💥 ${FUNCNAME[1]}: ${text}"
		fi
	else
		reset="$(tput sgr0 2>/dev/null || printf '\033[0m')"
		if [[ -n "${text}" ]]; then
			echo -e "$(tput bold 2>/dev/null; tput setaf 1 2>/dev/null)🧩 💥 ${FUNCNAME[1]}: ${text}${reset}"
		fi
	fi

	# Tell the logging function to log the message requested...
	[ -n "${text}" ] && system::log_item "🧩 💥 ${FUNCNAME[1]}: ${text}"

}


theme::write_warning() {
	local text=$1
	local color reset

	if [[ "${TERMUITXT}" == "nocolor" ]]; then
		[ -n "${text}" ] && echo "🧩 ⚠ ${FUNCNAME[1]}: ${text}"
	else
		color="$(tput bold 2>/dev/null; tput setaf 3 2>/dev/null)"
		reset="$(tput sgr0 2>/dev/null || printf '\033[0m')"
		[ -n "${text}" ] && echo -e "${color}🧩 ⚠ ${FUNCNAME[1]}: ${text}${reset}"
	fi

	# Tell the logging function to log the message requested...
	[ -n "${text}" ] && system::log_item "🧩 ⚠ ${FUNCNAME[1]}: ${text}"
	
}


theme::write_status() {
	local text=$1
	local color reset

	if [[ "${TERMUITXT}" == "nocolor" ]] ; then
		[ -n "${text}" ] && echo "🧩 ✓ ${FUNCNAME[1]}: ${text}"
	else
		color="$(tput bold 2>/dev/null; tput setaf 2 2>/dev/null)"
		reset="$(tput sgr0 2>/dev/null || printf '\033[0m')"
		[ -n "${text}" ] && echo -e "${color}🧩 ✓ ${FUNCNAME[1]}: ${text}${reset}"
	fi

	# Tell the logging function to log the message requested...
	[ -n "${text}" ] && system::log_item "🧩 ✓ ${FUNCNAME[1]}: ${text}"
	
}


theme::write_information() {
	local text=$1
	local color reset

	if [[ "${TERMUITXT}" == "nocolor" ]] ; then
		[ -n "${text}" ] && echo -e "🧩 🛈 ${FUNCNAME[1]}: ${text}"
	else
		color="$(tput bold 2>/dev/null; tput setaf 4 2>/dev/null)"
		reset="$(tput sgr0 2>/dev/null || printf '\033[0m')"
		[ -n "${text}" ] && echo -e "${color}🧩 🛈 ${FUNCNAME[1]}: ${text}${reset}"
	fi

	# Tell the logging function to log the message requested...
	system::log_item "🧩 🛈 ${FUNCNAME[1]}: ${text}"
	
}




theme::system::log_item() {
	if [[ -z $_LOGFILE ]]; then
		# If log file not set globally, set it to defaults for this function a.k.a. script name
		local date
		local logfile
		local scriptname

		scriptname=$(basename "${BASH_SOURCE[0]}")
		tla=${scriptname:0:3}
		touch "$logfile"
		date="$(date '+%Y/%m/%d %H:%M')"

		if [[ $EUID -ne 0 ]]; then
			local log_dir="${HOME}/.config/rtd/logs"
		else
			local log_dir=${_LOG_DIR:-"/var/log/${tla,,}"}
		fi

		if ! mkdir -p "$log_dir"; then
			printf "Error: could not create log directory %s\n" "$log_dir" >&2
			return 1
		fi

		local logfile="${log_dir}/${scriptname}.log"
	else 
		local logfile="${_LOGFILE}"
	fi


	# Format the log item based on the calling function for clear reading
	local log_prefix="${date}  ---"
	local log_type=""
	local log_message=""

	case "${FUNCNAME[1]}" in
		write_error)
			log_type="ERR!"
			log_message="$*"
		;;
		write_warning)
			log_type="WARN"
			log_message="$*"
		;;
		write_information)
			log_type="INFO"
			log_message="$*"
		;;
		write_host)
			log_type="HOST"
			log_message="$*"
		;;
		write_status)
			log_type="STAT"
			log_message="$*"
		;;
		*)
			log_type="LOGD"
			log_message="${FUNCNAME[1]}: $*"
		;;
	esac

	echo "${log_prefix} ${log_type} : ${log_message}" >> "$logfile"
}

theme::alias_missing_core_functions() {
	# Provide fallbacks for core logging helpers when the RTD library is not sourced.
	# Prefer existing core implementations; otherwise, define light wrappers that
	# delegate to the theme helpers so non-interactive shells still resolve them.
	#
	local theme_func core_func
	local -a theme_functions=(
		"theme::write_error"
		"theme::write_warning"
		"theme::write_status"
		"theme::write_information"
		"theme::system::log_item"
		"theme::term::set_colors"
	)

	for theme_func in "${theme_functions[@]}"; do
		core_func="${theme_func#theme::}"

		# Skip when a core implementation already exists.
		if declare -F "$core_func" >/dev/null 2>&1; then
			continue
		fi

		# Define a thin wrapper so generic calls resolve even without expand_aliases.
		if declare -F "$theme_func" >/dev/null 2>&1; then
			eval "${core_func}(){ ${theme_func} \"\$@\"; }"
		fi
	done
}






#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::::::::::::::                                          ::::::::::::::::::::::
#::::::::::::::          Execute tasks                   ::::::::::::::::::::::
#::::::::::::::                                          ::::::::::::::::::::::
#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::




main() {

	theme::alias_missing_core_functions

	case $1 in
		--gtk | --gnome )
			system::log_item "Requested installation of GTK themes..."
			theme::add_global --gtk
		;;
		--kde | --plasma )
			system::log_item "Requested installation of KDE themes..."
			theme::add_global --kde
		;;
		--all )
			write_information "Requested installation of ALL themes..."
			theme::add_global --kde
			theme::add_global --gtk
			theme::add_global --icon
			theme::install_terminal
		;;
		--icons | --icon)
			system::log_item "Installing icons only..."
			theme::add_global --icon
		;;
		--fonts | --font )
			system::log_item "Installing fonts only"
			theme::add_global --font
		;;
		--bash | --term | --terminal )
			system::log_item "Installing Nerd Fonts and the Starship Bash theme"
			theme::install_terminal
		;;
		--wallpaper | --backgrounds | --images )
			system::log_item "Installing Wallpapers only"
			theme::add_global --wallpaper
		;;
		--help )
			theme::help
		;;
		* )
			system::log_item "No preference stated. Autodetecting themes for current environment..."
			if  pgrep -f "plasmashell" ; then
				system::log_item "Found plasmashell; installing kde themes, icons, fonts and wallpapers..."
				theme::add_global --kde
				theme::add_global --icon
				theme::add_global --font || return 1
				theme::add_global --wallpaper
			elif  pgrep -f "gnome-shell"; then
				system::log_item "Found gnome-shell; installing gnome themes, icons, fonts and wallpapers..."
				theme::add_global --gtk
				theme::add_global --icon
				theme::add_global --font || return 1
				theme::add_global --wallpaper
			else
				system::log_item "Neither plasma or gnome was found! Only installing Icons, wallpapers and fonts."
				theme::add_global --icon
				theme::add_global --font || return 1
				theme::add_global --wallpaper
			fi
		;;
	esac
}

main "$*" || exit $?

#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::::::::::::::                                          ::::::::::::::::::::::
#::::::::::::::          Finalize.....                   ::::::::::::::::::::::
#::::::::::::::                                          ::::::::::::::::::::::
#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
unset _my_scriptdir
unset _potential_dependencies
unset _tmp
