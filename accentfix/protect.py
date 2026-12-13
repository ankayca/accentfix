"""Spans of text that no language plugin should touch.

* URLs, e-mail addresses, `inline code`;
* code-like tokens: paths, snake_case, camelCase, file.ext, a==b, words
  mixed with digits (mp3, h264), --flags;
* words that already contain one of the language's accented letters (typed
  on a native layout, so their other letters are what the writer meant).
"""

from __future__ import annotations

import re

_URL_RE = re.compile(r"(?:\b[a-zA-Z][a-zA-Z0-9+.-]*://|\bwww\.)\S+")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_CODE_RE = re.compile(r"`[^`\n]*`")
_TOKEN_RE = re.compile(r"\S+")
_EDGE_PUNCT = ".,;:!?\"'()[]{}<>«»“”‘’…"
_CODE_CHARS = re.compile(r"[_/\\=<>{}\[\]|#$@&*^~%+]|::|->|\(\)")
_INNER_DOT = re.compile(r"[A-Za-z0-9]\.[A-Za-z0-9]")
_CAMEL = re.compile(r"[a-z][A-Z]")
_LETTER_DIGIT = re.compile(r"[A-Za-z][0-9]|[0-9][A-Za-z]")
_WORD_RE = re.compile(r"[^\W\d_]+")


def looks_like_code(core: str) -> bool:
    if not core:
        return False
    if core.startswith("-") and len(core) > 1:
        return True  # --flag, -v
    return bool(
        _CODE_CHARS.search(core)
        or _INNER_DOT.search(core)
        or _CAMEL.search(core)
        or _LETTER_DIGIT.search(core)
    )


def protected_mask(text: str, accented: frozenset = frozenset()) -> list:
    """For each character of text, whether it must stay unchanged."""
    mask = [False] * len(text)

    def protect(a: int, b: int) -> None:
        for k in range(a, b):
            mask[k] = True

    for rx in (_URL_RE, _EMAIL_RE, _CODE_RE):
        for m in rx.finditer(text):
            protect(m.start(), m.end())

    for m in _TOKEN_RE.finditer(text):
        tok = m.group()
        lead = len(tok) - len(tok.lstrip(_EDGE_PUNCT))
        core = tok.strip(_EDGE_PUNCT)
        if looks_like_code(core):
            protect(m.start() + lead, m.start() + lead + len(core))

    if accented:
        for m in _WORD_RE.finditer(text):
            if any(c in accented for c in m.group()):
                protect(m.start(), m.end())
    return mask
