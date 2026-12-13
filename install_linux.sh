#!/usr/bin/env bash
# Install accentfix for the current user on Linux.
#   - creates a venv in ~/.local/share/accentfix/venv and installs accentfix into it
#   - installs ~/.local/bin/accentfix and ~/.local/bin/accentfix-selection
#   - checks the clipboard / typing tools for your session (X11 or Wayland)
#   - prints how to bind the shortcut in GNOME and KDE
# Nothing is installed system-wide; missing system packages are only listed.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
data_dir="${XDG_DATA_HOME:-$HOME/.local/share}/accentfix"
venv="$data_dir/venv"
bin_dir="$HOME/.local/bin"
hotkey_gnome="<Control><Alt>t"

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  [ok] %s\n' "$*"; }
miss() { printf '  [missing] %s\n' "$*"; }

pkg_cmd() {
    if command -v apt >/dev/null 2>&1; then echo "sudo apt install $*"
    elif command -v dnf >/dev/null 2>&1; then echo "sudo dnf install $*"
    elif command -v pacman >/dev/null 2>&1; then echo "sudo pacman -S $*"
    elif command -v zypper >/dev/null 2>&1; then echo "sudo zypper install $*"
    else echo "install with your package manager: $*"; fi
}

bold "1. Python"
if ! command -v python3 >/dev/null 2>&1; then
    miss "python3  ->  $(pkg_cmd python3)"; exit 1
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' \
    || { echo "  accentfix needs Python 3.8 or newer"; exit 1; }
ok "$(python3 --version)"

if [ ! -x "$venv/bin/python" ]; then
    mkdir -p "$data_dir"
    if ! python3 -m venv "$venv" 2>/dev/null; then
        miss "python3-venv  ->  $(pkg_cmd python3-venv)"; exit 1
    fi
fi
"$venv/bin/python" -m pip install --quiet --upgrade "$here"
ok "accentfix installed in $venv"

mkdir -p "$bin_dir"
ln -sf "$venv/bin/accentfix" "$bin_dir/accentfix"
install -m 755 "$here/linux/accentfix-selection.sh" "$bin_dir/accentfix-selection"
ln -sf "$venv/bin/trfix" "$bin_dir/trfix"
ok "$bin_dir/accentfix, $bin_dir/trfix (alias) and $bin_dir/accentfix-selection"

# A launcher entry, used by the KDE shortcut below.
apps_dir="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$apps_dir"
cat >"$apps_dir/accentfix.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=accentfix
Comment=Restore the accents of the selected text
Exec=$bin_dir/accentfix-selection
NoDisplay=true
StartupNotify=false
DESKTOP
if command -v kbuildsycoca5 >/dev/null 2>&1; then kbuildsycoca5 >/dev/null 2>&1 || true; fi
ok "$apps_dir/accentfix.desktop"

sample="$(printf 'cocuk gunes isigi' | "$venv/bin/accentfix" --lang tr --stdin)"
ok "test (tr): 'cocuk gunes isigi' -> '$sample'"
ok "languages: $("$venv/bin/accentfix" --list-languages | cut -f1 | tr '\n' ' ')"

bold "2. Clipboard and typing tools"
session="${XDG_SESSION_TYPE:-}"
if [ -z "$session" ]; then
    if [ -n "${WAYLAND_DISPLAY:-}" ]; then session=wayland; elif [ -n "${DISPLAY:-}" ]; then session=x11; else session=unknown; fi
fi
desktop="${XDG_CURRENT_DESKTOP:-unknown}"
echo "  session: $session, desktop: $desktop"

missing=()
check() { # check <command> <package>
    if command -v "$1" >/dev/null 2>&1; then ok "$1"; else miss "$1 (package $2)"; missing+=("$2"); fi
}

if [ "$session" = "wayland" ]; then
    check wl-copy wl-clipboard
    check wl-paste wl-clipboard
    case "$desktop" in
        *GNOME*|*KDE*|*Unity*|*Cinnamon*)
            # Mutter and KWin do not offer the virtual-keyboard protocol wtype uses.
            check ydotool ydotool
            # ydotool 1.x needs its daemon; 0.1.x (Debian 12, Ubuntu 22.04) does not.
            if command -v ydotool >/dev/null 2>&1 \
               && ! ydotool key --help 2>&1 | grep -qi "key sequence" \
               && ! pgrep -x ydotoold >/dev/null 2>&1; then
                echo "  [warn] ydotoold is not running; ydotool needs it. Start it with one of:"
                echo "         systemctl --user enable --now ydotool     (if your distro ships the unit)"
                echo "         sudo systemctl enable --now ydotool       (system-wide unit)"
                echo "         ydotoold &                                (needs write access to /dev/uinput)"
            fi
            ;;
        *)
            if command -v wtype >/dev/null 2>&1; then ok wtype
            elif command -v ydotool >/dev/null 2>&1; then ok ydotool
            else miss "wtype (package wtype) or ydotool"; missing+=(wtype); fi
            ;;
    esac
elif [ "$session" = "x11" ]; then
    check xclip xclip
    check xdotool xdotool
else
    echo "  [warn] could not tell X11 from Wayland; run this from your desktop session."
fi
check notify-send libnotify-bin

if [ ${#missing[@]} -gt 0 ]; then
    # shellcheck disable=SC2207
    uniq_pkgs=($(printf '%s\n' "${missing[@]}" | awk '!seen[$0]++'))
    echo
    echo "  Install the missing tools with:"
    echo "    $(pkg_cmd "${uniq_pkgs[@]}")"
fi

bold "3. Bind the shortcut"
cmd="$bin_dir/accentfix-selection"
cat <<EOF
  Command to bind: $cmd

  NOTE: Ctrl+Alt+T opens a terminal by default on GNOME/Ubuntu and KDE.
  Free it first, or pick another key (e.g. Ctrl+Alt+Y).

  GNOME (Settings app):
    1. Settings -> Keyboard -> Keyboard Shortcuts -> View and Customize Shortcuts
    2. Launchers -> Launch Terminal -> set it to something else (or Backspace to disable)
    3. Custom Shortcuts -> "+" (Add Shortcut)
         Name:     accentfix
         Command:  $cmd
         Shortcut: press Ctrl+Alt+T
    4. Click Add.

EOF

if command -v gsettings >/dev/null 2>&1 \
   && gsettings list-schemas 2>/dev/null | grep -qx org.gnome.settings-daemon.plugins.media-keys; then
    base=/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings
    current="$(gsettings get org.gnome.settings-daemon.plugins.media-keys custom-keybindings)"
    new_list="$(python3 - "$current" "$base/accentfix/" <<'PY'
import ast, sys
cur, path = sys.argv[1], sys.argv[2]
cur = cur.replace("@as ", "")
items = ast.literal_eval(cur) if cur.strip() else []
if path not in items:
    items.append(path)
print("[" + ", ".join(repr(i) for i in items) + "]")
PY
)"
    cat <<EOF
  GNOME (same thing from a terminal; keeps your other custom shortcuts):
    gsettings set org.gnome.settings-daemon.plugins.media-keys terminal "[]"
    gsettings set org.gnome.settings-daemon.plugins.media-keys custom-keybindings "$new_list"
    gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$base/accentfix/ name 'accentfix'
    gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$base/accentfix/ command '$cmd'
    gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$base/accentfix/ binding '$hotkey_gnome'

EOF
fi

cat <<EOF
  KDE Plasma 6:
    1. System Settings -> Keyboard -> Shortcuts
    2. Find Konsole (or "Launch Konsole") and change/remove its Ctrl+Alt+T
    3. "Add New" -> "Command or Script..."
         Command: $cmd
    4. Select the new entry, click "Add custom shortcut", press Ctrl+Alt+T, Apply.

  KDE Plasma 5 (two commands; the first frees Konsole's Ctrl+Alt+T):
    gdbus call --session --dest org.kde.kglobalaccel --object-path /kglobalaccel \\
      --method org.kde.KGlobalAccel.setForeignShortcut \\
      "['org.kde.konsole.desktop','_launch','Konsole','Konsole']" "@ai []"
    qdbus org.kde.kded5 /modules/khotkeys register_menuentry_shortcut accentfix.desktop "Ctrl+Alt+T"

  KDE Plasma 5 (by hand):
    1. System Settings -> Shortcuts -> Custom Shortcuts
    2. Edit -> New -> Global Shortcut -> Command/URL, name it accentfix
    3. Trigger tab: press Ctrl+Alt+T.  Action tab: Command/URL = $cmd
    4. Apply. (Free Ctrl+Alt+T under Shortcuts -> Konsole first.)

  Then select some text, e.g. "cocuk gunes isigi", and press the shortcut.
  Problems are logged to ${XDG_CACHE_HOME:-$HOME/.cache}/accentfix.log
EOF
