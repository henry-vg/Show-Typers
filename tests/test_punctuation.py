import random
from itertools import cycle, islice, pairwise

from show_typers.punctuation import (
    CLAUSE_MARKS,
    MAX_SENTENCE_WORDS,
    MIN_SENTENCE_WORDS,
    SENTENCE_ENDINGS,
    WRAPPERS,
    punctuate,
)

VOCABULARY = ["casa", "água", "tempo", "mundo", "vida"]
SAMPLE_SIZE = 3000
OPENINGS = "".join(opening for opening, _ in WRAPPERS)
CLOSINGS = "".join(closing for _, closing in WRAPPERS)


def generate(capitalize_sentences, seed=7):
    words = punctuate(cycle(VOCABULARY), random.Random(seed), capitalize_sentences)
    return list(islice(words, SAMPLE_SIZE))


def bare(token):
    return token.rstrip("".join(SENTENCE_ENDINGS + CLAUSE_MARKS)).strip(OPENINGS + CLOSINGS)


def ends_sentence(token):
    return token.endswith(SENTENCE_ENDINGS)


def test_punctuate_preserves_word_order_and_content():
    tokens = generate(capitalize_sentences=False)

    expected = list(islice(cycle(VOCABULARY), SAMPLE_SIZE))
    assert [bare(token) for token in tokens] == expected


def test_punctuate_ends_sentences_within_length_bounds():
    tokens = generate(capitalize_sentences=False)

    sentence_lengths = []
    length = 0
    for token in tokens:
        length += 1
        if ends_sentence(token):
            sentence_lengths.append(length)
            length = 0

    assert sentence_lengths
    assert all(MIN_SENTENCE_WORDS <= size <= MAX_SENTENCE_WORDS for size in sentence_lengths)


def test_punctuate_uses_every_kind_of_mark():
    text = " ".join(generate(capitalize_sentences=False))

    for mark in SENTENCE_ENDINGS + CLAUSE_MARKS + tuple(OPENINGS + CLOSINGS):
        assert mark in text


def test_punctuate_capitalizes_first_word_and_words_after_sentence_endings():
    tokens = generate(capitalize_sentences=True)

    assert bare(tokens[0])[0].isupper()
    assert all(
        bare(current)[0].isupper()
        for previous, current in pairwise(tokens)
        if ends_sentence(previous)
    )


def test_punctuate_keeps_lowercase_after_comma_and_mid_sentence():
    tokens = generate(capitalize_sentences=True)

    after_plain_or_comma = [
        current
        for previous, current in pairwise(tokens)
        if not previous.endswith(SENTENCE_ENDINGS + (";", ":"))
    ]
    assert all(bare(token)[0].islower() for token in after_plain_or_comma)


def test_punctuate_randomly_capitalizes_after_semicolon_and_colon():
    tokens = generate(capitalize_sentences=True)

    after_clause = [
        bare(current)[0].isupper()
        for previous, current in pairwise(tokens)
        if previous.endswith((";", ":"))
    ]
    assert True in after_clause
    assert False in after_clause


def test_punctuate_never_capitalizes_when_disabled():
    assert all(token == token.lower() for token in generate(capitalize_sentences=False))
