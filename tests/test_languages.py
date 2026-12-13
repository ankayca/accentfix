import pytest

from accentfix import available, fix, get_language
from accentfix.languages import Language


def test_turkish_is_available():
    assert "tr" in available()
    assert get_language("TR").name == "Turkish"


def test_unknown_language():
    with pytest.raises(ValueError, match="unknown language"):
        get_language("xx")


@pytest.mark.parametrize("code", available())
def test_plugin_contract(code):
    lang = get_language(code)
    assert isinstance(lang, Language)
    assert lang.code == code and lang.name
    assert lang.accented and set(lang.ascii_map) <= set(lang.accented)
    # Accented letters never change, and the length is kept.
    text = "".join(sorted(lang.accented)) + " plain ascii text 123"
    out = lang.convert(text, [False] * len(text))
    assert len(out) == len(text)
    assert out[: len(lang.accented)] == text[: len(lang.accented)]
    # Fully skipped text comes back as is.
    assert lang.convert("abc def", [True] * 7) == "abc def"


def test_empty_text():
    assert fix("") == ""
