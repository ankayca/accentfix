import pytest

from accentfix import clipboard, selection
from accentfix.clipboard import Backend, Snapshot, ToolMissing


class FakeBackend(Backend):
    """An in-memory clipboard plus an app with a text selection."""

    def __init__(self, clipboard_text="old clipboard", selected="cocuk gunes",
                 app_ignores_copy=False):
        self.clip = None if clipboard_text is None else ("UTF8_STRING", clipboard_text.encode())
        self.selected = selected
        self.app_ignores_copy = app_ignores_copy
        self.pasted = None
        self.events = []

    def targets(self):
        return [] if self.clip is None else ["TARGETS", self.clip[0]]

    def read(self, target):
        if self.clip is None or self.clip[0] != target:
            return None
        return self.clip[1]

    def write(self, data, target):
        self.clip = (target, data)

    def clear(self):
        self.clip = None

    def send_copy(self):
        self.events.append("copy")
        if self.selected and not self.app_ignores_copy:
            self.clip = ("UTF8_STRING", self.selected.encode())

    def send_paste(self):
        self.events.append("paste")
        self.pasted = self.clip[1].decode()


def run(backend, **kw):
    return selection.run_selection(backend, key_delay=0, copy_timeout=0.1,
                                   paste_settle=0, **kw)


def test_fixes_selection_and_restores_clipboard():
    b = FakeBackend()
    assert run(b) == selection.PASTED
    assert b.pasted == "çocuk güneş"
    assert b.clip == ("UTF8_STRING", b"old clipboard")


def test_nothing_selected_does_nothing():
    b = FakeBackend(selected="")
    assert run(b) == selection.NOTHING_SELECTED
    assert "paste" not in b.events
    assert b.clip == ("UTF8_STRING", b"old clipboard")


class KlipperBackend(FakeBackend):
    """Like KDE's Klipper: an emptied clipboard gets its last entry back."""

    def clear(self):
        pass


def test_nothing_selected_with_clipboard_manager_that_refills():
    b = KlipperBackend(selected="")
    assert run(b) == selection.NOTHING_SELECTED
    assert b.pasted is None
    assert b.clip == ("UTF8_STRING", b"old clipboard")


def test_selection_equal_to_old_clipboard_is_still_detected():
    # A marker goes on the clipboard before Ctrl+C, so this is not mistaken
    # for "nothing selected".
    b = FakeBackend(clipboard_text="cocuk", selected="cocuk")
    assert run(b) == selection.PASTED
    assert b.pasted == "çocuk"


def test_app_ignoring_ctrl_c_is_treated_as_nothing_selected():
    b = FakeBackend(app_ignores_copy=True)
    assert run(b) == selection.NOTHING_SELECTED
    assert b.pasted is None


def test_already_correct_text_is_not_pasted():
    b = FakeBackend(selected="çocuk güneş")
    assert run(b) == selection.UNCHANGED
    assert "paste" not in b.events
    assert b.clip == ("UTF8_STRING", b"old clipboard")


def test_empty_clipboard_stays_empty():
    b = FakeBackend(clipboard_text=None)
    run(b)
    assert b.clip is None


def test_image_clipboard_is_restored():
    b = FakeBackend()
    b.clip = ("image/png", b"\x89PNG...")
    run(b)
    assert b.clip == ("image/png", b"\x89PNG...")


def test_clipboard_restored_when_conversion_fails():
    b = FakeBackend()

    def boom(text):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        run(b, fix=boom)
    assert b.clip == ("UTF8_STRING", b"old clipboard")


def test_snapshot_prefers_text_over_html():
    b = FakeBackend()
    b.targets = lambda: ["text/html", "UTF8_STRING", "image/png"]
    assert b.snapshot().target == "UTF8_STRING"


# --- session detection and tool checks --------------------------------------

def test_detect_session():
    assert clipboard.detect_session({"XDG_SESSION_TYPE": "wayland"}) == "wayland"
    assert clipboard.detect_session({"XDG_SESSION_TYPE": "x11"}) == "x11"
    assert clipboard.detect_session({"WAYLAND_DISPLAY": "wayland-0"}) == "wayland"
    assert clipboard.detect_session({"DISPLAY": ":0"}) == "x11"
    with pytest.raises(ToolMissing):
        clipboard.detect_session({})


def test_missing_tools_name_the_package(monkeypatch):
    monkeypatch.setattr(clipboard.shutil, "which", lambda name: None)
    with pytest.raises(ToolMissing) as e:
        clipboard.X11Backend()
    msg = str(e.value)
    assert "xclip" in msg and "xdotool" in msg and "sudo apt install xclip xdotool" in msg

    with pytest.raises(ToolMissing) as e:
        clipboard.WaylandBackend()
    assert "sudo apt install wl-clipboard" in str(e.value)


def test_wayland_needs_a_typer(monkeypatch):
    monkeypatch.delenv("ACCENTFIX_TYPER", raising=False)
    monkeypatch.setattr(clipboard.shutil, "which",
                        lambda name: "/usr/bin/" + name if name.startswith("wl-") else None)
    with pytest.raises(ToolMissing) as e:
        clipboard.WaylandBackend()
    assert "ydotool" in str(e.value) and "wtype" in str(e.value)


def test_wayland_falls_back_from_wtype_to_ydotool(monkeypatch):
    monkeypatch.delenv("ACCENTFIX_TYPER", raising=False)
    monkeypatch.setattr(clipboard.shutil, "which", lambda name: "/usr/bin/" + name)
    calls = []

    class R:
        def __init__(self, rc):
            self.returncode, self.stdout, self.stderr = rc, b"", b"no virtual keyboard"

    def fake_run(cmd, data=None, timeout=2.0):
        if cmd == ["ydotool", "key", "--help"]:
            return R(0)  # 1.x help text: no key-name syntax
        calls.append(cmd)
        return R(1 if cmd[0] == "wtype" else 0)

    monkeypatch.setattr(clipboard, "_run", fake_run)
    b = clipboard.WaylandBackend()
    b.send_copy()
    b.send_paste()
    assert calls[0][0] == "wtype"
    assert calls[1] == ["ydotool", "key", "29:1", "46:1", "46:0", "29:0"]
    assert calls[2] == ["ydotool", "key", "29:1", "47:1", "47:0", "29:0"]  # no wtype retry


def test_ydotool_0_1_uses_key_names(monkeypatch):
    monkeypatch.setenv("ACCENTFIX_TYPER", "ydotool")
    monkeypatch.setattr(clipboard.shutil, "which", lambda name: "/usr/bin/" + name)
    calls = []

    class R:
        returncode, stderr = 0, b""

        def __init__(self, out=b""):
            self.stdout = out

    def fake_run(cmd, data=None, timeout=2.0):
        calls.append(cmd)
        if cmd[-1] == "--help":
            return R(b"Each key sequence can be any number of modifiers and keys, "
                     b"separated by plus (+)\nFor example: alt+r Alt+F4")
        return R()

    monkeypatch.setattr(clipboard, "_run", fake_run)
    b = clipboard.WaylandBackend()
    b.send_copy()
    b.send_paste()
    assert calls == [["ydotool", "key", "--help"],
                     ["ydotool", "key", "ctrl+c"], ["ydotool", "key", "ctrl+v"]]
