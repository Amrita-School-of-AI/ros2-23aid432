#!/usr/bin/env bash
# Install ROS 2 Jazzy and every package the 23AID432 labs use on Ubuntu 24.04.
#
#   ./install-ubuntu.sh                  install, or bring an install up to date
#   ./install-ubuntu.sh --domain-id 17   also set ROS_DOMAIN_ID=17 in ~/.bashrc
#   ./install-ubuntu.sh --dry-run        print the commands without running them
#
# Safe to run again: every step checks whether it is already done. Run it as your
# normal user (not with sudo); it calls sudo itself where root is needed.
# The package list is ros-packages.txt in the same folder.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKG_LIST="$HERE/ros-packages.txt"
DRY_RUN=0
DOMAIN_ID=""

usage() { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run) DRY_RUN=1; shift ;;
        --domain-id)
            [[ $# -ge 2 ]] || { echo "--domain-id needs a value"; exit 2; }
            DOMAIN_ID="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $1"; usage; exit 2 ;;
    esac
done

step() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
skip() { printf '    already done: %s\n' "$*"; }
run()  {
    printf '    + %s\n' "$*"
    if [[ $DRY_RUN -eq 0 ]]; then "$@"; fi
}

# --- checks --------------------------------------------------------------------
step "Checking the system"
if [[ $EUID -eq 0 ]]; then
    echo "Run this as your normal user, not as root. It uses sudo where needed."
    exit 1
fi
# shellcheck disable=SC1091
. /etc/os-release
# Ubuntu 24.04 and its derivatives (Linux Mint 22, Pop!_OS 24.04) share the
# codename noble, which is what the ROS packages are built for.
CODENAME="${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}"
if [[ "$CODENAME" != "noble" ]]; then
    echo "This script is for Ubuntu 24.04 'noble' (found ${PRETTY_NAME:-unknown})."
    echo "On other systems use the Docker or pixi route in README.md."
    exit 1
fi
if [[ ! -f "$PKG_LIST" ]]; then
    echo "Package list not found: $PKG_LIST"
    exit 1
fi
if [[ -n "$DOMAIN_ID" ]] && ! [[ "$DOMAIN_ID" =~ ^[0-9]+$ && "$DOMAIN_ID" -le 101 ]]; then
    echo "--domain-id must be a whole number from 0 to 101."
    exit 1
fi
mapfile -t PACKAGES < <(sed -e 's/#.*//' -e 's/[[:space:]]//g' "$PKG_LIST" | grep -v '^$')
echo "    ${PRETTY_NAME:-$CODENAME}, ${#PACKAGES[@]} packages in $(basename "$PKG_LIST")"

# --- locale --------------------------------------------------------------------
step "UTF-8 locale"
if locale 2>/dev/null | grep -qi 'utf-\?8'; then
    skip "a UTF-8 locale is active"
else
    run sudo apt-get update
    run sudo apt-get install -y locales
    run sudo locale-gen en_US en_US.UTF-8
    run sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
    export LANG=en_US.UTF-8
fi

# --- repositories --------------------------------------------------------------
step "Ubuntu universe repository"
if grep -rqsE '^(Components:.*universe|deb .* universe)' \
        /etc/apt/sources.list /etc/apt/sources.list.d/; then
    skip "universe is enabled"
else
    run sudo apt-get install -y software-properties-common
    run sudo add-apt-repository -y universe
fi

step "ROS 2 apt repository (ros2-apt-source)"
if dpkg -s ros2-apt-source >/dev/null 2>&1; then
    skip "ros2-apt-source is installed"
else
    run sudo apt-get update
    run sudo apt-get install -y curl
    if [[ $DRY_RUN -eq 0 ]]; then
        ROS_APT_SOURCE_VERSION=$(curl -fsSL -o /dev/null -w '%{url_effective}' \
            https://github.com/ros-infrastructure/ros-apt-source/releases/latest \
            | awk -F/ '{print $NF}')
    else
        ROS_APT_SOURCE_VERSION="<latest>"
    fi
    DEB_URL="https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.${CODENAME}_all.deb"
    TMP_DEB="/tmp/ros2-apt-source.deb"
    run curl -fL -o "$TMP_DEB" "$DEB_URL"
    run sudo dpkg -i "$TMP_DEB"
    run rm -f "$TMP_DEB"
fi

# --- packages ------------------------------------------------------------------
step "Installing the lab packages"
MISSING=()
for p in "${PACKAGES[@]}"; do
    dpkg -s "$p" >/dev/null 2>&1 || MISSING+=("$p")
done
run sudo apt-get update
if [[ ${#MISSING[@]} -eq 0 ]]; then
    skip "all ${#PACKAGES[@]} packages are installed (upgrading them if newer)"
    run sudo apt-get install -y --only-upgrade "${PACKAGES[@]}"
else
    echo "    missing: ${MISSING[*]}"
    run sudo apt-get install -y "${PACKAGES[@]}"
fi

# --- rosdep --------------------------------------------------------------------
step "rosdep"
if [[ -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then
    skip "rosdep is initialised"
else
    run sudo rosdep init
fi
run rosdep update

# --- shell setup ---------------------------------------------------------------
step "Shell setup in ~/.bashrc"
add_line() {
    if grep -qxF "$1" "$HOME/.bashrc" 2>/dev/null; then
        skip "$1"
    else
        printf '    + append to ~/.bashrc: %s\n' "$1"
        if [[ $DRY_RUN -eq 0 ]]; then echo "$1" >> "$HOME/.bashrc"; fi
    fi
}
add_line "source /opt/ros/jazzy/setup.bash"
add_line "source /usr/share/colcon_argcomplete/hook/colcon-argcomplete.bash"
# Keep ROS 2 discovery on this laptop: fifty laptops share the classroom Wi-Fi.
add_line "export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST"
# rosdep knows Ubuntu by name only: on Linux Mint or Pop!_OS it stops with
# "Unsupported OS". Tell it this system is Ubuntu 24.04.
if [[ "${ID:-}" != "ubuntu" ]]; then
    add_line "export ROS_OS_OVERRIDE=ubuntu:24.04:noble"
fi
if [[ -n "$DOMAIN_ID" ]]; then
    if grep -q '^export ROS_DOMAIN_ID=' "$HOME/.bashrc" 2>/dev/null; then
        echo "    + replace ROS_DOMAIN_ID in ~/.bashrc with $DOMAIN_ID"
        if [[ $DRY_RUN -eq 0 ]]; then
            sed -i "s/^export ROS_DOMAIN_ID=.*/export ROS_DOMAIN_ID=$DOMAIN_ID/" "$HOME/.bashrc"
        fi
    else
        add_line "export ROS_DOMAIN_ID=$DOMAIN_ID"
    fi
fi

step "Workspace ~/ros2_ws"
if [[ -d "$HOME/ros2_ws/src" ]]; then
    skip "$HOME/ros2_ws/src exists"
else
    run mkdir -p "$HOME/ros2_ws/src"
fi

# --- summary -------------------------------------------------------------------
step "Done"
if [[ $DRY_RUN -eq 0 ]]; then
    set +u
    # shellcheck disable=SC1091
    source /opt/ros/jazzy/setup.bash
    set -u
    echo "    ROS_DISTRO=$ROS_DISTRO"
    echo "    ros2: $(command -v ros2)"
    echo "    gz:   $(gz sim --versions 2>/dev/null | head -n1 || echo 'not found')"
fi
echo "    Open a new terminal (or run: source ~/.bashrc) before using ros2."
