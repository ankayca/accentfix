"""Linux clipboard and keystroke backends for the --selection flow.

X11:     xclip (clipboard) + xdotool (Ctrl+C / Ctrl+V)
Wayland: wl-clipboard (wl-copy / wl-paste) + wtype or ydotool

Windows does its clipboard work in windows/accentfix.ahk instead.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass

INSTALL_HINTS = {
    "xclip": "xclip",
    "xdotool": "xdotool",
    "wl-copy": "wl-clipboard",
    "wl-paste": "wl-clipboard",
    "wtype": "wtype",
    "ydotool": "ydotool",
}

# Clipboard types we prefer to save and restore, best first.
_TEXT_TARGETS = (
    "UTF8_STRING",
    "text/plain;charset=utf-8",
    "text/plain",
    "STRING",
    "TEXT",
)


class ToolMissing(RuntimeError):
    """A required external program is not installed or does not work."""


def install_hint(*packages: str) -> str:
    pkgs = " ".join(dict.fromkeys(packages))
    return (
        f"  Debian/Ubuntu: sudo apt install {pkgs}\n"
        f"  Fedora:        sudo dnf install {pkgs}\n"
        f"  Arch:          sudo pacman -S {pkgs}\n"
        f"  openSUSE:      sudo zypper install {pkgs}"
    )


def _require(*tools: str) -> None:
    missing = [t for t in tools if shutil.which(t) is None]
    if missing:
        pkgs = [INSTALL_HINTS.get(t, t) for t in missing]
        raise ToolMissing(
            f"accentfix needs {', '.join(missing)}, which is not installed.\n"
            f"Install it with:\n{install_hint(*pkgs)}"
        )


def detect_session(env: dict | None = None) -> str:
    """Return 'wayland' or 'x11'."""
    env = os.environ if env is None else env
    kind = env.get("XDG_SESSION_TYPE", "").lower()
    if kind in ("wayland", "x11"):
        return kind
    if env.get("WAYLAND_DISPLAY"):
        return "wayland"
    if env.get("DISPLAY"):
        return "x11"
    raise ToolMissing(
        "accentfix could not find a graphical session (neither WAYLAND_DISPLAY nor "
        "DISPLAY is set). Run it from your desktop's keyboard shortcut."
    )


@dataclass
class Snapshot:
    """What was on the clipboard before accentfix touched it."""
    target: str
    data: bytes


def _run(cmd: list[str], data: bytes | None = None, timeout: float = 2.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd, input=data, capture_output=True, timeout=timeout, check=False
    )


def _spawn_owner(cmd: list[str], data: bytes) -> None:
    """Start xclip -i / wl-copy, which fork to keep serving the clipboard.

    Their output must not be captured: the forked child would hold the pipe
    open and the call would never return.
    """
    p = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    p.communicate(data, timeout=2.0)


class Backend:
    name = "base"

    def targets(self) -> list[str]: ...
    def read(self, target: str) -> bytes | None: ...
    def write(self, data: bytes, target: str) -> None: ...
    def clear(self) -> None: ...
    def send_copy(self) -> None: ...
    def send_paste(self) -> None: ...

    text_target = "UTF8_STRING"

    def read_text(self) -> str | None:
        data = self.read(self.text_target)
        if not data:
            return None
        return data.decode("utf-8", errors="surrogateescape")

    def write_text(self, text: str) -> None:
        self.write(text.encode("utf-8", errors="surrogateescape"), self.text_target)

    def snapshot(self) -> Snapshot | None:
        targets = self.targets()
        choice = next((t for t in _TEXT_TARGETS if t in targets), None)
        if choice is None:
            choice = next((t for t in targets if t.startswith("image/")), None)
        if choice is None:
            return None
        data = self.read(choice)
        if data is None:
            return None
        return Snapshot(choice, data)

    def restore(self, snap: Snapshot | None) -> None:
        if snap is None:
            self.clear()
        else:
            self.write(snap.data, snap.target)


class X11Backend(Backend):
    name = "x11"
    text_target = "UTF8_STRING"

    def __init__(self) -> None:
        _require("xclip", "xdotool")

    def targets(self) -> list[str]:
        r = _run(["xclip", "-selection", "clipboard", "-t", "TARGETS", "-o"])
        if r.returncode != 0:
            return []
        return r.stdout.decode("utf-8", "replace").split()

    def read(self, target: str) -> bytes | None:
        r = _run(["xclip", "-selection", "clipboard", "-t", target, "-o"])
        return r.stdout if r.returncode == 0 else None

    def write(self, data: bytes, target: str) -> None:
        _spawn_owner(["xclip", "-selection", "clipboard", "-t", target, "-i"], data)

    def clear(self) -> None:
        self.write(b"", self.text_target)

    def _key(self, combo: str) -> None:
        # --clearmodifiers lifts the Ctrl/Alt of the hotkey while we type.
        r = _run(["xdotool", "key", "--clearmodifiers", combo])
        if r.returncode != 0:
            raise ToolMissing(f"xdotool failed: {r.stderr.decode(errors='replace').strip()}")

    def send_copy(self) -> None:
        self._key("ctrl+c")

    def send_paste(self) -> None:
        self._key("ctrl+v")


# Linux input-event key codes, for ydotool 1.x.
_KEY_LEFTCTRL, _KEY_C, _KEY_V = 29, 46, 47


class WaylandBackend(Backend):
    name = "wayland"
    text_target = "text/plain;charset=utf-8"

    def __init__(self, typer: str | None = None) -> None:
        _require("wl-copy", "wl-paste")
        typer = typer or os.environ.get("ACCENTFIX_TYPER")
        if typer:
            _require(typer)
            self.typers = [typer]
        else:
            self.typers = [t for t in ("wtype", "ydotool") if shutil.which(t)]
        if not self.typers:
            raise ToolMissing(
                "accentfix needs wtype or ydotool to press Ctrl+C / Ctrl+V on Wayland.\n"
                "wtype works on wlroots compositors (Sway, Hyprland); GNOME and KDE\n"
                "need ydotool (and its ydotoold service running).\n"
                f"Install one with:\n{install_hint('ydotool')}\n"
                "  or: sudo apt install wtype"
            )

    def targets(self) -> list[str]:
        r = _run(["wl-paste", "--list-types"])
        if r.returncode != 0:
            return []
        return r.stdout.decode("utf-8", "replace").splitlines()

    def read(self, target: str) -> bytes | None:
        r = _run(["wl-paste", "--no-newline", "--type", target])
        return r.stdout if r.returncode == 0 else None

    def read_text(self) -> str | None:
        # "text" lets wl-paste pick whichever text type the app offers.
        r = _run(["wl-paste", "--no-newline", "--type", "text"])
        if r.returncode != 0 or not r.stdout:
            return None
        return r.stdout.decode("utf-8", errors="surrogateescape")

    def write(self, data: bytes, target: str) -> None:
        _spawn_owner(["wl-copy", "--type", target], data)

    def clear(self) -> None:
        _run(["wl-copy", "--clear"])

    _names: bool | None = None

    def _ydotool_uses_names(self) -> bool:
        """True for ydotool 0.1.x, which takes "ctrl+c" rather than key codes.

        Asked from the help text instead of by trying a syntax: a wrong guess
        would press keys in whatever window has focus.
        """
        if self._names is None:
            r = _run(["ydotool", "key", "--help"])
            text = (r.stdout + r.stderr).decode("utf-8", "replace")
            self._names = "key sequence" in text.lower() or "alt+f4" in text.lower()
        return self._names

    def _key(self, letter: str) -> None:
        errors = []
        for typer in list(self.typers):
            if typer == "wtype":
                cmds = [["wtype", "-M", "ctrl", "-k", letter, "-m", "ctrl"]]
            elif self._ydotool_uses_names():
                # ydotool 0.1.x (Debian 12, Ubuntu 22.04): key names
                cmds = [["ydotool", "key", f"ctrl+{letter}"]]
            else:
                # ydotool 1.x: raw key codes
                code = _KEY_C if letter == "c" else _KEY_V
                cmds = [["ydotool", "key", f"{_KEY_LEFTCTRL}:1", f"{code}:1",
                         f"{code}:0", f"{_KEY_LEFTCTRL}:0"]]
            for cmd in cmds:
                r = _run(cmd)
                if r.returncode == 0:
                    # Remember what works so the paste goes the same way.
                    self.typers = [typer]
                    return
                errors.append(f"{' '.join(cmd[:2])}: "
                              f"{r.stderr.decode(errors='replace').strip() or 'failed'}")
        raise ToolMissing(
            "Could not send Ctrl+" + letter.upper() + " on Wayland:\n  "
            + "\n  ".join(errors)
            + "\nOn GNOME/KDE use ydotool and make sure ydotoold is running "
              "(systemctl --user enable --now ydotool, or see the README)."
        )

    def send_copy(self) -> None:
        self._key("c")

    def send_paste(self) -> None:
        self._key("v")


def get_backend(env: dict | None = None) -> Backend:
    session = detect_session(env)
    return WaylandBackend() if session == "wayland" else X11Backend()
