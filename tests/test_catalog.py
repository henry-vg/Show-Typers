import json

import pytest

from show_typers.catalog import NoDictionariesError, find_source_index, load_catalog
from show_typers.dictionaries import Dictionary
from show_typers.random_characters import RandomCharacters

SOURCES = [
    Dictionary("English", ("house",)),
    Dictionary("1k", ("casa",), group="Portuguese"),
    Dictionary("Default", ("casa",), group="Portuguese"),
]


def test_load_catalog_lists_dictionaries_then_random_with_portuguese_selected(tmp_path):
    for name, data in (
        ("en", {"label": "English", "words": ["house"]}),
        ("pt", {"group": "Portuguese", "label": "Default", "words": ["casa"]}),
    ):
        (tmp_path / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")

    catalog = load_catalog(tmp_path)

    assert [source.label for source in catalog.word_sources] == ["English", "Default", "Random"]
    assert isinstance(catalog.word_sources[-1], RandomCharacters)
    assert catalog.default_index == 1


def test_load_catalog_rejects_directory_without_dictionaries(tmp_path):
    with pytest.raises(NoDictionariesError, match="No dictionaries found"):
        load_catalog(tmp_path)


def test_find_source_index_matches_label_ignoring_case():
    assert find_source_index(SOURCES, "english") == 0


def test_find_source_index_matches_first_source_of_group():
    assert find_source_index(SOURCES, "portuguese") == 1


def test_find_source_index_falls_back_to_first_source():
    assert find_source_index(SOURCES, "Klingon") == 0
