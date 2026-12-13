"""Turkish: restores ç ğ ı ö ş ü (and İ) in text typed without them.

A Python 3 port of Deniz Yüret's pattern-based algorithm (turkish-mode for
Emacs), following the public-domain Python port by Emre Sevinç. For each of
the letters c g i o s u the algorithm looks at up to 10 letters on each side,
lowercased and with the letters already decided before it marked in upper
case, and picks the decision of the most specific (lowest rank) pattern that
matches.

Only the ASCII letters c g i o s u (and capitals) are ever changed; letters
that are already Turkish stay. URLs, code and words typed correctly are
protected by accentfix.protect before this runs.
"""

from __future__ import annotations

import string
from typing import Sequence

from ._patterns import PATTERNS

CONTEXT_SIZE = 10

_TOGGLE = {
    "c": "ç", "C": "Ç", "g": "ğ", "G": "Ğ", "o": "ö", "O": "Ö",
    "u": "ü", "U": "Ü", "i": "ı", "I": "İ", "s": "ş", "S": "Ş",
}
# The ASCII letters the algorithm may change.
_CANDIDATES = frozenset(_TOGGLE)

TURKISH_CHARS = frozenset("çÇğĞıİöÖşŞüÜ")

_ASCIIFY = {
    "ç": "c", "Ç": "C", "ğ": "g", "Ğ": "G", "ö": "o", "Ö": "O",
    "ü": "u", "Ü": "U", "ı": "i", "İ": "I", "ş": "s", "Ş": "S",
}

# Context after the letter: plain lowercase ASCII.
_DOWNCASE_ASCIIFY = {}
for _ch in string.ascii_uppercase:
    _DOWNCASE_ASCIIFY[_ch] = _ch.lower()
    _DOWNCASE_ASCIIFY[_ch.lower()] = _ch.lower()
_DOWNCASE_ASCIIFY.update({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ö": "o", "Ö": "o",
    "ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
})

# Context before the letter: letters with Turkish forms are marked in upper
# case (ı is "I", while i and İ are "i").
_UPCASE_ACCENTS = {}
for _ch in string.ascii_uppercase:
    _UPCASE_ACCENTS[_ch] = _ch.lower()
    _UPCASE_ACCENTS[_ch.lower()] = _ch.lower()
_UPCASE_ACCENTS.update({
    "ç": "C", "Ç": "C", "ğ": "G", "Ğ": "G", "ö": "O", "Ö": "O",
    "ı": "I", "İ": "i", "ş": "S", "Ş": "S", "ü": "U", "Ü": "U",
    # Deviation from the original, which reads a plain "I" as "i": in Turkish
    # an ASCII capital I is dotless (the algorithm turns the dotted ones into
    # İ before it gets here), so it is marked like ı. This fixes all-caps and
    # capitalised words such as IŞIKLARI, HIZLI, ÇALIŞIYOR, Işıkları.
    "I": "I",
})


def _context(chars: list[str], point: int) -> str:
    """Return the pattern-matching window around chars[point] ('X')."""
    size = CONTEXT_SIZE
    s = [" "] * (2 * size + 1)
    s[size] = "X"

    # After the letter: the rest of the word, then at most one space.
    i = size + 1
    space = False
    index = point + 1
    n = len(chars)
    while i < len(s) and not space and index < n:
        x = _DOWNCASE_ASCIIFY.get(chars[index])
        if x is None:
            i += 1
            space = True
        else:
            s[i] = x
            i += 1
        index += 1
    s = s[:i]

    # Before the letter: as far as the window goes, runs of non-letters
    # collapsed into one space.
    i = size - 1
    space = False
    index = point - 1
    while i >= 0 and index >= 0:
        x = _UPCASE_ACCENTS.get(chars[index])
        if x is None:
            if not space:
                i -= 1
                space = True
        else:
            s[i] = x
            i -= 1
            space = False
        index -= 1
    return "".join(s)


def _match_pattern(patterns: dict, chars: list[str], point: int) -> bool:
    rank = 2 * len(patterns)
    ctx = _context(chars, point)
    n = len(ctx)
    for start in range(CONTEXT_SIZE + 1):
        for end in range(CONTEXT_SIZE + 1, n + 1):
            r = patterns.get(ctx[start:end])
            if r and abs(r) < abs(rank):
                rank = r
    return rank > 0


def _needs_toggle(chars: list[str], point: int) -> bool:
    ch = chars[point]
    # Only ASCII candidates reach here, so ch is its own ASCII form.
    patterns = PATTERNS[ch.lower()]
    m = _match_pattern(patterns, chars, point)
    if ch == "I":
        # Upper-case ASCII I is the capital of ı: the 'i' patterns say when
        # the letter is dotless, so a capital I gets its dot when they don't.
        return not m
    return m


# --- entry point ----------------------------------------------------------

def deasciify(text: str, skip: Sequence[bool] | None = None) -> str:
    """Restore Turkish letters, leaving characters with skip[i] True alone."""
    chars = list(text)
    for i, ch in enumerate(chars):
        if ch not in _CANDIDATES or (skip is not None and skip[i]):
            continue
        if _needs_toggle(chars, i):
            chars[i] = _TOGGLE[ch]
    return "".join(chars)
