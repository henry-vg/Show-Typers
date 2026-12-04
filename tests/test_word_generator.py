import random
from itertools import islice, pairwise

from show_typers.config import TextOptions
from show_typers.word_generator import build_word_stream, random_words


def test_random_words_yields_only_words_from_the_list():
    words = ["a", "b", "c"]

    generated = list(islice(random_words(words, random.Random(1)), 200))

    assert set(generated) <= set(words)


def test_random_words_never_repeats_consecutively():
    generated = list(islice(random_words(["a", "b"], random.Random(1)), 200))

    assert all(previous != current for previous, current in pairwise(generated))


def test_random_words_repeats_when_list_has_a_single_distinct_word():
    assert list(islice(random_words(["a", "a"]), 3)) == ["a", "a", "a"]


def test_build_word_stream_applies_vocabulary_options():
    options = TextOptions(punctuation=False, capitals=False, diacritics=False)

    words = set(islice(build_word_stream(["Ação", "Pé"], options, random.Random(1)), 50))

    assert words == {"acao", "pe"}


def test_build_word_stream_splits_multi_word_entries_in_sequence():
    options = TextOptions(punctuation=False, capitals=True)

    words = list(islice(build_word_stream(["nicht nur"], options, random.Random(1)), 4))

    assert words == ["nicht", "nur", "nicht", "nur"]


def test_build_word_stream_adds_punctuation_when_enabled():
    options = TextOptions(punctuation=True, capitals=True)

    words = list(islice(build_word_stream(["casa", "vida"], options, random.Random(1)), 50))

    assert words[0].lstrip('"(')[0].isupper()
    assert any(word.endswith((".", "?", "!")) for word in words)


def test_build_word_stream_inserts_numbers_when_enabled():
    options = TextOptions(numbers=True)

    words = list(islice(build_word_stream(["casa", "vida"], options, random.Random(1)), 200))

    assert any(word.isdigit() for word in words)
    assert all(word in {"casa", "vida"} for word in words if not word.isdigit())


def test_build_word_stream_punctuates_inserted_numbers():
    options = TextOptions(numbers=True, punctuation=True)

    words = list(islice(build_word_stream(["casa", "vida"], options, random.Random(3)), 500))

    assert any(word[:1].isdigit() and not word.isdigit() for word in words)
