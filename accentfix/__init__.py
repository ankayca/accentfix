"""accentfix: restore the accents of text typed on an English keyboard."""

from __future__ import annotations

from .languages import available, get_language
from .protect import protected_mask

__all__ = ["fix", "available", "get_language", "__version__"]
__version__ = "0.2.0"

DEFAULT_LANG = "tr"


def fix(text: str, lang: str = DEFAULT_LANG, protect: bool = True) -> str:
    """Return text with the accents of `lang` restored.

    With protect=False, URLs, code-like tokens and words that already hold an
    accented letter are converted too; accented letters themselves never change.
    """
    if not text:
        return text
    language = get_language(lang)
    skip = protected_mask(text, language.accented) if protect else [False] * len(text)
    out = language.convert(text, skip)
    assert len(out) == len(text), f"{lang} plugin changed the text length"
    return out
