from show_typers.config import TextOptions
from show_typers.vocabulary import prepare_vocabulary, strip_diacritics


def test_strip_diacritics_removes_accents_and_cedilla():
    assert strip_diacritics("Ação, avô, naïve, Ñandú") == "Acao, avo, naive, Nandu"


def test_strip_diacritics_keeps_letters_without_decomposition():
    assert strip_diacritics("straße ø") == "straße ø"


def test_prepare_vocabulary_keeps_words_when_capitals_and_diacritics_are_on():
    options = TextOptions(capitals=True, diacritics=True)

    assert prepare_vocabulary(["Brasil", "ação"], options) == ["Brasil", "ação"]


def test_prepare_vocabulary_lowercases_when_capitals_are_off():
    options = TextOptions(capitals=False, diacritics=True)

    assert prepare_vocabulary(["Brasil", "Ação"], options) == ["brasil", "ação"]


def test_prepare_vocabulary_strips_diacritics_when_off():
    options = TextOptions(capitals=True, diacritics=False)

    assert prepare_vocabulary(["Ação", "pé"], options) == ["Acao", "pe"]


def test_prepare_vocabulary_removes_duplicates_created_by_options_preserving_order():
    options = TextOptions(capitals=False, diacritics=False)

    assert prepare_vocabulary(["avô", "casa", "avó", "Casa"], options) == ["avo", "casa"]
