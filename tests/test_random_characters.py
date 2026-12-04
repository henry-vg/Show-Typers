import random
from itertools import islice

import pytest
from show_typers.config import TextOptions
from show_typers.random_characters import (
    ACCENTED,
    DIGITS,
    LOWERCASE,
    MAX_LENGTH,
    MIN_LENGTH,
    PUNCTUATION,
    UPPERCASE,
    RandomCharacters,
    character_groups,
)

SAMPLE_SIZE = 2000
NOTHING = TextOptions(punctuation=False, numbers=False, capitals=False, diacritics=False)


def sample(options, seed=1):
    return list(islice(RandomCharacters().word_stream(options, random.Random(seed)), SAMPLE_SIZE))


def test_random_characters_label():
    assert RandomCharacters().label == "Random"


def test_character_groups_always_include_lowercase():
    assert character_groups(NOTHING) == [(LOWERCASE, 6)]


@pytest.mark.parametrize(
    ("option", "pool"),
    [
        ("capitals", UPPERCASE),
        ("diacritics", ACCENTED),
        ("numbers", DIGITS),
        ("punctuation", PUNCTUATION),
    ],
)
def test_character_groups_add_pool_for_each_enabled_option(option, pool):
    options = TextOptions(**{**NOTHING.__dict__, option: True})

    pools = [group for group, _ in character_groups(options)]

    assert pools == [LOWERCASE, pool]


def test_character_groups_add_uppercase_accents_when_capitals_and_diacritics_are_on():
    options = TextOptions(capitals=True, diacritics=True)

    pools = [group for group, _ in character_groups(options)]

    assert ACCENTED + ACCENTED.upper() in pools


def test_word_stream_yields_strings_within_length_bounds():
    lengths = {len(word) for word in sample(TextOptions())}

    assert lengths == set(range(MIN_LENGTH, MAX_LENGTH + 1))


def test_word_stream_uses_only_lowercase_when_every_option_is_off():
    assert set("".join(sample(NOTHING))) <= set(LOWERCASE)


def test_word_stream_uses_every_enabled_group():
    options = TextOptions(punctuation=True, numbers=True, capitals=True, diacritics=True)

    characters = set("".join(sample(options)))

    for pool in (LOWERCASE, UPPERCASE, ACCENTED, DIGITS, PUNCTUATION):
        assert characters & set(pool)
    assert characters <= set(
        LOWERCASE + UPPERCASE + ACCENTED + ACCENTED.upper() + DIGITS + PUNCTUATION
    )


def test_word_stream_favors_lowercase_letters():
    options = TextOptions(punctuation=True, numbers=True, capitals=True, diacritics=True)

    characters = "".join(sample(options))

    lowercase_share = sum(char in LOWERCASE for char in characters) / len(characters)
    assert lowercase_share > 0.4
