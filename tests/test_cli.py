import os
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_cli(*args, data=b"", module="accentfix"):
    env = dict(os.environ, PYTHONPATH=ROOT)
    # A non-UTF-8 locale must not matter: accentfix reads and writes bytes.
    env["PYTHONIOENCODING"] = "latin-1"
    env["LC_ALL"] = "C"
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        input=data, capture_output=True, env=env, timeout=30,
    )


def test_stdin_utf8_round_trip():
    src = "cocuk gunes isigi\r\nzaten doğru: ÇĞİÖŞÜ çğıöşü\n"
    r = run_cli("--stdin", data=src.encode("utf-8"))
    assert r.returncode == 0, r.stderr
    assert r.stdout.decode("utf-8") == "çocuk güneş ışığı\r\nzaten doğru: ÇĞİÖŞÜ çğıöşü\n"


def test_stdin_bom_is_dropped():
    r = run_cli("--stdin", data="﻿sac".encode("utf-8"))
    assert r.stdout.decode("utf-8") == "saç"


def test_stdin_invalid_utf8_passes_through():
    r = run_cli("--stdin", data=b"cocuk \xff\xfe gunes")
    assert r.stdout == "çocuk ".encode() + b"\xff\xfe" + " güneş".encode()


def test_text_arguments():
    r = run_cli("acik", "kapi")
    assert r.stdout.decode("utf-8").strip() == "açık kapı"


def test_startup_time():
    # The spec asks for under ~300 ms. Measured end to end, including
    # Python's own start; the bound is loose so slow CI machines still pass.
    t = time.perf_counter()
    r = run_cli("--stdin", data=b"cocuk")
    elapsed = time.perf_counter() - t
    assert r.returncode == 0
    assert elapsed < 1.0, f"{elapsed * 1000:.0f} ms"


@pytest.mark.skipif(sys.platform == "win32", reason="Linux flow")
def test_selection_without_session_gives_clear_error():
    env = {k: v for k, v in os.environ.items()
           if k not in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_SESSION_TYPE")}
    env["PYTHONPATH"] = ROOT
    env["PATH"] = "/nonexistent"  # also keeps notify-send away
    r = subprocess.run([sys.executable, "-m", "accentfix", "--selection"],
                       capture_output=True, env=env, timeout=30)
    assert r.returncode == 2
    assert b"graphical session" in r.stderr


def test_lang_option_and_unknown_language():
    assert run_cli("--lang", "tr", "acik").stdout.decode("utf-8") == "açık\n"
    r = run_cli("--lang", "xx", "acik")
    assert r.returncode == 2 and b"unknown language 'xx'" in r.stderr


def test_list_languages():
    out = run_cli("--list-languages").stdout.decode("utf-8")
    assert "tr\tTurkish" in out


def test_trfix_alias():
    env = dict(os.environ, PYTHONPATH=ROOT)
    code = "import sys; sys.argv=['trfix','acik']; from accentfix.cli import main_tr; main_tr()"
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, env=env, timeout=30)
    assert r.stdout.decode("utf-8") == "açık\n"
