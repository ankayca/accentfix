# accentfix

Restore the accents of text typed on an English keyboard, in any app, with one hotkey.

```
tr:  cocuk gunes isigi   ->  çocuk güneş ışığı
tr:  ISTANBUL'a gittim   ->  İSTANBUL'a gittim
```

Select the text and press **Ctrl+Alt+T**. accentfix copies the selection,
restores the accents, pastes the result over the selection and puts your old
clipboard back. With nothing selected it does nothing.

## Languages

| Code | Language | Engine | Accuracy (words) |
|---|---|---|---|
| `tr` | Turkish | Deniz Yüret's pattern-based deasciifier | 98.8% |

More languages are planned. Each one is a plugin in
`accentfix/languages/<code>/`; see [Adding a language](#adding-a-language).
Pick a language with `--lang`, `$ACCENTFIX_LANG` or `Lang=` in the Windows
config. The default is `tr`.

## How it works

- **Core:** `accentfix.fix(text, lang)` runs the shared protection rules
  (`accentfix/protect.py`), then the language plugin. The rules leave these alone:
  - URLs, e-mail addresses and `` `inline code` ``;
  - paths, `snake_case`, `camelCase`, `file.ext`, `a==b`, words mixed with digits (`mp3`, `h264`) and `--flags`;
  - whole words that already contain an accented letter of that language (typed on a native layout).

  Pass `--no-protect` to switch these rules off. Accented letters are never changed.
- **Turkish (`tr`):** a Python 3 port of Deniz Yüret's pattern-based
  deasciifier. Its pattern table (~13,000 patterns) comes from the
  public-domain Python 2 port by Emre Sevinç, `turkish-deasciifier` 0.1 on
  PyPI. That package is from 2010 and runs on Python 2 only, so the table is
  vendored in `accentfix/languages/tr/_patterns.py`, regenerated with
  `tools/build_patterns.py`. It has no dependencies, and a run takes about
  30 ms including Python's start.

  One change from the original algorithm: an ASCII capital `I` that stays
  dotless is read as `ı` in the context of the letters after it. This fixes
  all-caps words (`HIZLI`, `IŞIKLARI`), and the original port's own test
  sentences still come out identical.
- **The hotkey belongs to the OS**, so no Python process runs in the background:
  - **Windows:** `windows/accentfix.ahk` (AutoHotkey v2) binds the hotkey and
    does the clipboard work itself: `ClipboardAll` to save and restore,
    `ClipWait` with a timeout. It runs `python -m accentfix --lang <Lang> --stdin`
    hidden, with UTF-8 bytes over pipes in both directions, so accented letters
    survive whatever the console code page is.
  - **Linux:** your desktop's shortcut runs `accentfix-selection`, which runs
    `accentfix --selection`. That uses xclip + xdotool on X11, and wl-clipboard
    plus wtype or ydotool on Wayland.

## CLI

```bash
echo "cocuk gunes isigi" | accentfix --stdin       # çocuk güneş ışığı (default: tr)
accentfix --lang tr acik kapi                     # açık kapı
accentfix --list-languages
accentfix --selection                             # the copy -> fix -> paste flow (Linux)
accentfix --stdin --no-protect < file.txt         # convert URLs/code-like tokens too
trfix acik kapi                                   # alias for accentfix --lang tr
```

## Setup: Windows

Requirements: Python 3.8+ and [AutoHotkey v2](https://www.autohotkey.com/).

```powershell
powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
# or install AutoHotkey too, use another hotkey, pick the language:
powershell -ExecutionPolicy Bypass -File .\install_windows.ps1 -InstallAutoHotkey -Hotkey "^!y" -Lang tr
```

The installer:

- runs `pip install --user` on this folder;
- tests the UTF-8 round trip;
- writes `%APPDATA%\accentfix\accentfix.ini`;
- copies `accentfix.ahk` into your Startup folder and starts it.

## Setup: Linux

```bash
./install_linux.sh
```

The installer makes a venv in `~/.local/share/accentfix/venv` (a venv works on
distributions that block `pip install --user`). It also adds
`~/.local/bin/accentfix` and `~/.local/bin/accentfix-selection`. Then it checks the
tools for your session and lists the `apt`/`dnf`/`pacman` command for any that
are missing, and prints the exact steps to bind the shortcut. It never uses
`sudo` itself.

| Session | Needs |
|---|---|
| X11 | `xclip`, `xdotool` |
| Wayland, GNOME / KDE | `wl-clipboard`, `ydotool` (1.x, with `ydotoold` running) |
| Wayland, Sway / Hyprland / other wlroots | `wl-clipboard`, `wtype` (or `ydotool`) |

Then bind `~/.local/bin/accentfix-selection` to a shortcut:

- **GNOME:** Settings → Keyboard → View and Customize Shortcuts → Custom
  Shortcuts → **+**. Set Command to `~/.local/bin/accentfix-selection` (the full
  path) and Shortcut to Ctrl+Alt+T. The installer also prints the equivalent
  `gsettings` commands, which keep your other custom shortcuts.
- **KDE Plasma 6:** System Settings → Keyboard → Shortcuts → Add New →
  Command or Script, then give it Ctrl+Alt+T.
- **KDE Plasma 5:** the installer prints two commands that free Konsole's
  Ctrl+Alt+T and bind accentfix through KDE's Custom Shortcuts service. By
  hand: System Settings → Shortcuts → Custom Shortcuts → Edit → New → Global
  Shortcut → Command/URL.

**Ctrl+Alt+T opens a terminal by default on GNOME/Ubuntu and KDE.** Free it
first (GNOME: Launchers → Launch Terminal; KDE: Konsole), or pick another key.

Errors show up as a desktop notification and in `~/.cache/accentfix.log`.

## Changing the hotkey

- **Windows:** edit `Hotkey=` in `%APPDATA%\accentfix\accentfix.ini`. It uses
  AutoHotkey syntax: `^` Ctrl, `!` Alt, `+` Shift, `#` Win, so `^!y` is
  Ctrl+Alt+Y and `#t` is Win+T. Then right-click the tray icon → Reload Script.
  Or rerun the installer with `-Hotkey`.
- **Linux:** change the shortcut in GNOME/KDE settings. accentfix itself has no
  hotkey.

### Tuning

| Windows (`accentfix.ini`) | Linux (environment) | Default | What it is |
|---|---|---|---|
| `CopyTimeout` | `ACCENTFIX_COPY_TIMEOUT` | 0.6 s | how long to wait for Ctrl+C to fill the clipboard |
| `PasteDelay` | `ACCENTFIX_PASTE_DELAY` | 300 ms / 0.3 s | wait after Ctrl+V before restoring the clipboard |
| (KeyWait) | `ACCENTFIX_KEY_DELAY` | 0.15 s | time to let go of the hotkey's Ctrl/Alt |
| `Python` | `ACCENTFIX_PYTHON` | from installer | Python interpreter to use |
| | `ACCENTFIX_TYPER` | auto | force `wtype` or `ydotool` |

On Linux, set these in the shortcut's command, for example
`env ACCENTFIX_PASTE_DELAY=0.6 /home/you/.local/bin/accentfix-selection`.

## Accuracy (Turkish)

`pytest` prints this report at the end of every run. The corpus is 42
correctly written sentences (`tests/corpus_tr.py`). Each was turned into ASCII,
the way an English layout types it, and then fixed:

```
words:     252/255 = 98.8%
sentences: 39/42 = 92.9% exactly right
  wrong: 'lostu' (should be 'loştu')
  wrong: 'basım' (should be 'başım')
  wrong: 'Golün' (should be 'Gölün')
```

The remaining errors are real ambiguities for a pattern-based method:
*basım* ("printing") is a valid word too. Correctly written text comes back
unchanged for all 42 sentences.

```bash
pip install pytest && python -m pytest
```

## Known limitations

- **Simulated keystrokes can be blocked.** Some apps ignore synthetic
  Ctrl+C/Ctrl+V: games, some remote-desktop/VM windows, apps running as
  administrator when AutoHotkey is not (Windows UIPI), and secure fields.
  accentfix then sees "nothing selected" and does nothing.
- **Terminals** use Ctrl+Shift+C/V, so accentfix does not work inside terminal
  emulators.
- **Apps that copy the whole line when nothing is selected** (VS Code,
  JetBrains IDEs) will have that line fixed and pasted back.
- **Wayland:**
  - GNOME (Mutter) and KDE (KWin) do not support the virtual-keyboard protocol
    `wtype` needs, so use `ydotool`. It needs the `ydotoold` daemon and write
    access to `/dev/uinput` (the `input` group or a udev rule).
  - Debian 12 and Ubuntu 22.04 ship the old ydotool 0.1.x. accentfix detects it
    and uses its `ctrl+c` syntax. 0.1.x works without `ydotoold`, but then
    adds about 100 ms per keystroke.
  - If the hotkey's Ctrl/Alt are still held when the keystrokes go out, raise
    `ACCENTFIX_KEY_DELAY`.
- **Clipboard restore keeps one format.** The old clipboard comes back as plain
  text (or as an image if it had no text). Rich formatting (HTML/RTF) in it is
  lost on Linux. On Windows `ClipboardAll` restores everything.
- **Clipboard history managers** (Windows Win+V, KDE Klipper, GNOME
  extensions) will record the intermediate copies. On Linux these include a
  `accentfix-marker-…` entry. accentfix puts that marker on the clipboard before
  Ctrl+C to detect "nothing selected", because Klipper refills an emptied
  clipboard.
- **Ctrl+Alt is AltGr** on many European layouts. On the Turkish Q layout,
  AltGr+T types ₺, so Ctrl+Alt+T clashes with that if you also use a Turkish
  layout.
- The algorithm decides letter by letter from at most 10 letters of context.
  It cannot settle real ambiguities (*basım*/*başım*, *sac*/*saç*) from
  meaning. A word that is correct English (`sac`, `cocktail`) can be
  "fixed" if it sits in Turkish context; use `` `code` `` or undo (Ctrl+Z).

## Adding a language

1. Create `accentfix/languages/<code>/__init__.py`, using the ISO 639-1 code
   (`de`, `ro`, `pl`, ...). In it, subclass `accentfix.languages.Language`:

   ```python
   from ..base import Language

   class German(Language):
       code = "de"
       name = "German"
       accented = frozenset("äöüßÄÖÜẞ")          # letters only a native layout types
       ascii_map = {"ä": "a", "ö": "o", "ü": "u", "ß": "s", "Ä": "A", "Ö": "O", "Ü": "U", "ẞ": "S"}

       def convert(self, text, skip):
           # Return text with accents restored. Leave characters where
           # skip[i] is True alone, and keep the length unchanged.
           ...

   LANGUAGE = German()
   ```

   `convert` must return text of the same length: plugins replace letters,
   they never insert or remove any. If a language needs that (German
   `ae` → `ä`), the interface has to grow first.
2. Add `tests/corpus_<code>.py` with at least 30 correctly written sentences,
   and a `tests/test_<code>.py` like `tests/test_turkish.py`.
   `tests/test_languages.py` checks every plugin against the interface on its own.
3. Add the language to the table at the top of this README.

## Layout

```
accentfix/
  __init__.py       fix(text, lang), available(), get_language()
  protect.py        URL / e-mail / code / already-accented protection
  languages/
    base.py         the Language interface
    tr/             Turkish plugin (deasciifier + vendored pattern table)
  clipboard.py      X11 / Wayland backends
  selection.py      copy -> fix -> paste -> restore flow
  cli.py            `accentfix` command (and `trfix` alias)
windows/accentfix.ahk         AutoHotkey v2 script
linux/accentfix-selection.sh  shortcut entry point
install_windows.ps1, install_linux.sh
tests/            pytest suite + per-language corpora
tools/build_patterns.py   regenerates the Turkish pattern table
```

## Credits and license

- Turkish algorithm and pattern table: Deniz Yüret (turkish-mode for Emacs).
- Python port by Emre Sevinç, released into the public domain.
- accentfix code: MIT (see LICENSE).
