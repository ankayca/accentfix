import re

import pytest

from functools import partial

from accentfix import fix, get_language

from corpus_tr import SENTENCES

deasciify = partial(fix, lang="tr")
asciify = get_language("tr").asciify

WORD = re.compile(r"\w+")


# --- the user's examples ---------------------------------------------------

@pytest.mark.parametrize("ascii_text, expected", [
    ("cocuk gunes isigi", "çocuk güneş ışığı"),
    ("sac", "saç"),
    ("acik", "açık"),
    ("isik", "ışık"),
    ("ISTANBUL", "İSTANBUL"),
    ("Izmir", "İzmir"),
])
def test_examples_from_spec(ascii_text, expected):
    assert deasciify(ascii_text) == expected


# --- ambiguous words, decided by context -----------------------------------

@pytest.mark.parametrize("ascii_text, expected", [
    ("Sacimi kestirdim.", "Saçımı kestirdim."),
    ("Kapi acik kalmis.", "Kapı açık kalmış."),
    ("Isik yanmiyor.", "Işık yanmıyor."),
    ("Sinav sonuclari aciklandi.", "Sınav sonuçları açıklandı."),
    ("Kirmizi isikta dur.", "Kırmızı ışıkta dur."),
    ("Bu bir sir.", "Bu bir sır."),
    ("Ogretmen ogrencilere odev verdi.", "Öğretmen öğrencilere ödev verdi."),
    ("Agac dallari kirildi.", "Ağaç dalları kırıldı."),
    ("Kus ucup gitti.", "Kuş uçup gitti."),
    ("Ilk once sut ic.", "İlk önce süt iç."),
])
def test_ambiguous_words_in_context(ascii_text, expected):
    assert deasciify(ascii_text) == expected


# --- capitals ----------------------------------------------------------------

@pytest.mark.parametrize("ascii_text, expected", [
    ("ISTANBUL", "İSTANBUL"),
    ("IZMIR", "İZMİR"),
    ("Izmir'e gidiyorum", "İzmir'e gidiyorum"),
    ("ISIKLARI KAPAT", "IŞIKLARI KAPAT"),
    ("Isik", "Işık"),
    ("COCUK", "ÇOCUK"),
    ("GUNES", "GÜNEŞ"),
    ("BUYUKCE BIR TOPAC", "BÜYÜKÇE BİR TOPAÇ"),
    ("Cagri Bey geldi.", "Çağrı Bey geldi."),
])
def test_capitals(ascii_text, expected):
    assert deasciify(ascii_text) == expected


# --- text that is already correct ------------------------------------------

@pytest.mark.parametrize("text", SENTENCES)
def test_correct_text_is_unchanged(text):
    assert deasciify(text) == text


def test_existing_turkish_letters_are_never_changed():
    # 'ç', 'ı' etc. typed on purpose stay, even where the algorithm alone
    # would pick the ASCII letter.
    text = "çocuk Çocuk ıslak İnce şu Şu ğ ö ü"
    assert deasciify(text) == text


def test_word_with_turkish_letter_is_left_alone():
    # "gunes" is fixed, "güneş" (already typed on a Turkish layout) is kept,
    # and "dogru" next to it is still fixed.
    assert deasciify("gunes güneş dogru") == "güneş güneş doğru"


def test_fixing_twice_changes_nothing():
    once = deasciify("cocuk gunes isigi, ISTANBUL ve Izmir")
    assert deasciify(once) == once


# --- punctuation, whitespace, non-Latin text -------------------------------

def test_punctuation_and_whitespace_kept():
    text = "  Gunes (dogdu)!\tCocuk -- \"agladi\"?\n\nSon...  "
    assert deasciify(text) == "  Güneş (doğdu)!\tÇocuk -- \"ağladı\"?\n\nSon...  "


def test_crlf_and_emoji_kept():
    assert deasciify("cocuk 😀\r\ngunes 🌞\r\n") == "çocuk 😀\r\ngüneş 🌞\r\n"


def test_empty_and_non_letters():
    assert deasciify("") == ""
    assert deasciify("123 456 !?") == "123 456 !?"
    assert deasciify("Привет мир") == "Привет мир"


# --- URLs, e-mails, code-like tokens ---------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("https://ornek.com/cocuk/sac?q=gunes adresine bak",
     "https://ornek.com/cocuk/sac?q=gunes adresine bak"),
    ("www.cicekci.com sitesinden aldim", "www.cicekci.com sitesinden aldım"),
    ("Bana ali.cicek@ornek.com.tr adresinden yaz", "Bana ali.cicek@ornek.com.tr adresinden yaz"),
    ("`os.path.join` cok kullanisli", "`os.path.join` çok kullanışlı"),
    ("`git commit -m sacma` komutu", "`git commit -m sacma` komutu"),
    ("user_count degiskeni bos", "user_count değişkeni boş"),
    ("getUserCount fonksiyonu calisiyor", "getUserCount fonksiyonu çalışıyor"),
    ("config.json dosyasini ac", "config.json dosyasını aç"),
    ("/usr/local/bin/sicak klasoru", "/usr/local/bin/sicak klasörü"),
    ("C:\\Users\\cocuk\\Desktop yolu", "C:\\Users\\cocuk\\Desktop yolu"),
    ("--no-cache secenegi", "--no-cache seçeneği"),
    ("mp3 ve h264 dosyalari", "mp3 ve h264 dosyaları"),
    ("a==b ise dogru", "a==b ise doğru"),
    ("Kodu (cocuk.py) acin.", "Kodu (cocuk.py) açın."),
])
def test_protected_tokens(text, expected):
    assert deasciify(text) == expected


def test_no_protect_converts_everything():
    assert deasciify("user_count bos", protect=False) == "user_count boş"
    assert deasciify("cocuk.py", protect=False) == "çocuk.py"


# --- accuracy on the corpus ------------------------------------------------

def corpus_accuracy():
    words = right_words = right_sentences = 0
    errors = []
    for expected in SENTENCES:
        got = deasciify(asciify(expected))
        exp_words, got_words = WORD.findall(expected), WORD.findall(got)
        assert len(exp_words) == len(got_words)
        for e, g in zip(exp_words, got_words):
            words += 1
            if e == g:
                right_words += 1
            else:
                errors.append((e, g))
        right_sentences += got == expected
    return {
        "sentences": len(SENTENCES),
        "right_sentences": right_sentences,
        "words": words,
        "right_words": right_words,
        "errors": errors,
    }


def test_corpus_accuracy():
    r = corpus_accuracy()
    assert r["sentences"] >= 30
    assert r["right_words"] / r["words"] >= 0.95, r["errors"]
