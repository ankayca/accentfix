"""The interface a language plugin implements."""

from __future__ import annotations

from typing import Sequence


class Language:
    """Restores the accented letters of one language in ASCII-typed text.

    A plugin lives in accentfix/languages/<code>/ and its __init__.py defines
    LANGUAGE, an instance of a Language subclass. See README "Adding a language".
    """

    #: ISO 639-1 code, also the --lang value, e.g. "tr".
    code: str = ""
    #: English name, for --list-languages.
    name: str = ""
    #: Letters that only a native keyboard layout types. A word holding any of
    #: them is left alone, and convert() must never change them.
    accented: frozenset = frozenset()
    #: Accented letter -> the ASCII letter people type instead.
    ascii_map: dict = {}

    def convert(self, text: str, skip: Sequence[bool]) -> str:
        """Return text with accents restored.

        skip[i] is True for characters that must stay as they are (URLs, code,
        words already typed correctly). The result must have the same length
        as text: plugins replace letters, they never insert or remove any.
        """
        raise NotImplementedError

    def asciify(self, text: str) -> str:
        """Strip this language's accents (what an English layout produces)."""
        return "".join(self.ascii_map.get(c, c) for c in text)
