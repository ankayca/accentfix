"""Turkish: Deniz Yüret's pattern-based deasciifier."""

from ..base import Language
from .deasciifier import TURKISH_CHARS, _ASCIIFY, deasciify


class Turkish(Language):
    code = "tr"
    name = "Turkish"
    accented = TURKISH_CHARS
    ascii_map = _ASCIIFY

    def convert(self, text, skip):
        return deasciify(text, skip)


LANGUAGE = Turkish()
