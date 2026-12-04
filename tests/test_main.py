from show_typers.__main__ import find_source_index
from show_typers.dictionaries import Dictionary

SOURCES = [
    Dictionary("English", ("house",)),
    Dictionary("1k", ("casa",), group="Portuguese"),
    Dictionary("Default", ("casa",), group="Portuguese"),
]


def test_find_source_index_matches_label_ignoring_case():
    assert find_source_index(SOURCES, "english") == 0


def test_find_source_index_matches_first_source_of_group():
    assert find_source_index(SOURCES, "portuguese") == 1


def test_find_source_index_falls_back_to_first_source():
    assert find_source_index(SOURCES, "Klingon") == 0
