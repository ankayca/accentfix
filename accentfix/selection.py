"""The copy -> fix -> paste -> restore-clipboard flow (Linux)."""

from __future__ import annotations

import os
import time
import uuid
from typing import Callable

from .clipboard import Backend, get_backend
from . import fix as _fix

NOTHING_SELECTED = "nothing-selected"
UNCHANGED = "unchanged"
PASTED = "pasted"


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def _wait_for_text(backend: Backend, timeout: float, marker: str) -> str | None:
    deadline = time.monotonic() + timeout
    while True:
        text = backend.read_text()
        if text and text != marker:
            return text
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.03)


def run_selection(
    backend: Backend | None = None,
    fix: Callable[[str], str] = _fix,
    key_delay: float | None = None,
    copy_timeout: float | None = None,
    paste_settle: float | None = None,
) -> str:
    """Fix the selected text in place. Returns one of the status strings."""
    backend = backend or get_backend()
    key_delay = _env_float("ACCENTFIX_KEY_DELAY", 0.15) if key_delay is None else key_delay
    copy_timeout = _env_float("ACCENTFIX_COPY_TIMEOUT", 0.6) if copy_timeout is None else copy_timeout
    paste_settle = _env_float("ACCENTFIX_PASTE_DELAY", 0.3) if paste_settle is None else paste_settle

    # Give the user a moment to let go of the hotkey's Ctrl/Alt.
    time.sleep(key_delay)
    saved = backend.snapshot()
    try:
        # Put a unique marker on the clipboard first: whatever replaces it
        # after Ctrl+C is the selection, and if the marker is still there
        # nothing was selected. (Emptying the clipboard is not enough: KDE's
        # Klipper refills an empty clipboard with its last entry.)
        marker = f"accentfix-marker-{uuid.uuid4().hex}"
        backend.write_text(marker)
        backend.send_copy()
        text = _wait_for_text(backend, copy_timeout, marker)
        if not text:
            return NOTHING_SELECTED
        fixed = fix(text)
        if fixed == text:
            return UNCHANGED
        backend.write_text(fixed)
        backend.send_paste()
        # The target app reads the clipboard after it gets Ctrl+V; restoring
        # too early would paste the old clipboard instead.
        time.sleep(paste_settle)
        return PASTED
    finally:
        backend.restore(saved)
