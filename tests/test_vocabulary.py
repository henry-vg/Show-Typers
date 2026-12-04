import pytest

from show_typers.config import TextOptions
from show_typers.vocabulary import (
    is_number,
    is_punctuation,
    is_symbol,
    prepare_vocabulary,
    strip_diacritics,
    strip_numbers,
    strip_punctuation,
    strip_symbols,
)


@pytest.mark.parametrize(
    ("char", "punctuation", "number", "symbol"),
    [
        ("-", True, False, False),
        ("'", True, False, False),
        ("7", False, True, False),
        ("½", False, True, False),
        ("$", False, False, True),
        ("°", False, False, True),
        ("@", False, False, True),
        ("a", False, False, False),
    ],
)
def test_character_classes(char, punctuation, number, symbol):
    assert (is_punctuation(char), is_number(char), is_symbol(char)) == (punctuation, number, symbol)


def test_strip_diacritics_removes_accents_and_cedilla():
    assert strip_diacritics("Ação, avô, naïve, Ñandú") == "Acao, avo, naive, Nandu"


def test_strip_diacritics_keeps_letters_without_decomposition():
    assert strip_diacritics("straße ø") == "straße ø"


def test_strip_punctuation_replaces_punctuation_with_spaces():
    assert strip_punctuation("guarda-chuva, a@b") == "guarda chuva  a@b"


def test_strip_numbers_replaces_numerals_with_spaces():
    assert strip_numbers("covid19 ½") == "covid    "


def test_strip_symbols_replaces_symbols_with_spaces():
    assert strip_symbols("a@b R$5 30°-") == "a b R 5 30 -"


def test_prepare_vocabulary_keeps_words_when_every_option_is_on():
    options = TextOptions(
        punctuation=True, numbers=True, symbols=True, capitals=True, diacritics=True
    )
    words = ["Brasil", "ação", "guarda-chuva", "covid19", "R$"]

    assert prepare_vocabulary(words, options) == words


def test_prepare_vocabulary_splits_on_punctuation_when_off():
    options = TextOptions(punctuation=False, numbers=True)

    assert prepare_vocabulary(["guarda-chuva", "d'água"], options) == ["guarda chuva", "d água"]


def test_prepare_vocabulary_splits_on_numbers_when_off():
    options = TextOptions(punctuation=True, numbers=False)

    assert prepare_vocabulary(["covid19", "mp3player"], options) == ["covid", "mp player"]


def test_prepare_vocabulary_splits_on_symbols_when_off():
    options = TextOptions(symbols=False)

    assert prepare_vocabulary(["R$", "a+b"], options) == ["r", "a b"]


def test_prepare_vocabulary_lowercases_when_capitals_are_off():
    options = TextOptions(capitals=False, diacritics=True)

    assert prepare_vocabulary(["Brasil", "Ação"], options) == ["brasil", "ação"]


def test_prepare_vocabulary_strips_diacritics_when_off():
    options = TextOptions(capitals=True, diacritics=False)

    assert prepare_vocabulary(["Ação", "pé"], options) == ["Acao", "pe"]


def test_prepare_vocabulary_removes_duplicates_created_by_options_preserving_order():
    options = TextOptions(capitals=False, diacritics=False)

    assert prepare_vocabulary(["avô", "casa", "avó", "Casa"], options) == ["avo", "casa"]


def test_prepare_vocabulary_drops_words_left_empty_and_collapses_spaces():
    options = TextOptions(punctuation=False, numbers=False, symbols=False)

    assert prepare_vocabulary(["123", "--", "$", "a - b"], options) == ["a b"]
