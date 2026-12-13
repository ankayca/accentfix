#!/usr/bin/env bash
# accentfix-selection: fix the selected text in place.
# Bind this script to a keyboard shortcut (GNOME / KDE settings).
# Arguments are passed on, e.g. `accentfix-selection --lang tr`; the language
# can also come from $ACCENTFIX_LANG (default: tr).
#
# Python is looked up in this order:
#   1. $ACCENTFIX_PYTHON
#   2. the venv made by install_linux.sh (~/.local/share/accentfix/venv)
#   3. python3, with this repository on PYTHONPATH (running from a checkout)
# Errors go to ~/.cache/accentfix.log and to a desktop notification.

set -u

log_dir="${XDG_CACHE_HOME:-$HOME/.cache}"
log="$log_dir/accentfix.log"
mkdir -p "$log_dir"

venv_python="${XDG_DATA_HOME:-$HOME/.local/share}/accentfix/venv/bin/python"
script_dir="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"

if [ -n "${ACCENTFIX_PYTHON:-}" ]; then
    py="$ACCENTFIX_PYTHON"
elif [ -x "$venv_python" ]; then
    py="$venv_python"
elif command -v python3 >/dev/null 2>&1; then
    py="python3"
    export PYTHONPATH="$script_dir/..${PYTHONPATH:+:$PYTHONPATH}"
else
    msg="accentfix: python3 is not installed (sudo apt install python3)"
    echo "$msg" >>"$log"
    command -v notify-send >/dev/null && notify-send -a accentfix accentfix "$msg"
    exit 2
fi

err="$("$py" -m accentfix --selection "$@" 2>&1 >/dev/null)"
status=$?
if [ $status -ne 0 ]; then
    { date '+%F %T'; echo "$err"; } >>"$log"
    # accentfix already shows a notification for missing tools (exit 2).
    if [ $status -ne 2 ] && command -v notify-send >/dev/null; then
        notify-send -a accentfix accentfix "accentfix failed, see $log"
    fi
fi
exit $status
