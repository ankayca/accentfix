"""Command-line entry point: accentfix [--lang tr] --stdin | --selection | TEXT..."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

from . import DEFAULT_LANG, __version__, available, fix, get_language


def _read_stdin() -> str:
    # Read bytes and decode UTF-8 ourselves, whatever the console code page
    # is (on Windows the AHK script sends UTF-8 through a pipe).
    data = sys.stdin.buffer.read()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return data.decode("utf-8", errors="surrogateescape")


def _write_stdout(text: str) -> None:
    sys.stdout.buffer.write(text.encode("utf-8", errors="surrogateescape"))
    sys.stdout.buffer.flush()


def _notify(message: str) -> None:
    """Show an error as a desktop notification: a hotkey has no terminal."""
    if shutil.which("notify-send"):
        try:
            subprocess.run(["notify-send", "-a", "accentfix", "accentfix", message],
                           timeout=2, check=False)
        except (OSError, subprocess.SubprocessError):
            pass


def main(argv: list | None = None, prog: str = "accentfix") -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Restore the accents of text typed on an English keyboard "
                    "(tr: cocuk gunes isigi -> çocuk güneş ışığı).",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stdin", action="store_true",
                      help="read text from stdin, print the fixed text")
    mode.add_argument("--selection", action="store_true",
                      help="fix the selected text in place (Linux; bind to a shortcut)")
    mode.add_argument("--list-languages", action="store_true",
                      help="list the supported languages")
    parser.add_argument("-l", "--lang",
                        default=os.environ.get("ACCENTFIX_LANG", DEFAULT_LANG),
                        help="language code (default: $ACCENTFIX_LANG or %(default)s)")
    parser.add_argument("--no-protect", action="store_true",
                        help="also convert URLs, e-mails, code-like tokens and words "
                             "that already contain accented letters")
    parser.add_argument("--version", action="version", version=f"accentfix {__version__}")
    parser.add_argument("text", nargs="*", help="text to fix (instead of --stdin)")
    args = parser.parse_args(argv)

    if args.list_languages:
        for code in available():
            _write_stdout(f"{code}\t{get_language(code).name}\n")
        return 0

    try:
        get_language(args.lang)
    except ValueError as e:
        print(f"{prog}: {e}", file=sys.stderr)
        if args.selection:
            _notify(str(e))
        return 2

    def convert(text: str) -> str:
        return fix(text, args.lang, protect=not args.no_protect)

    if args.selection:
        if sys.platform == "win32":
            print(f"{prog}: on Windows the hotkey is handled by windows/accentfix.ahk; "
                  "use --stdin for piping.", file=sys.stderr)
            return 2
        from .clipboard import ToolMissing
        from .selection import run_selection
        try:
            run_selection(fix=convert)
        except ToolMissing as e:
            print(f"{prog}: {e}", file=sys.stderr)
            _notify(str(e))
            return 2
        return 0

    if args.text:
        _write_stdout(convert(" ".join(args.text)) + "\n")
        return 0

    if args.stdin or not sys.stdin.isatty():
        _write_stdout(convert(_read_stdin()))
        return 0

    parser.print_help()
    return 1


def main_tr() -> int:
    """`trfix`: the original Turkish-only command, kept as an alias."""
    return main(["--lang", "tr", *sys.argv[1:]], prog="trfix")


if __name__ == "__main__":
    sys.exit(main())
