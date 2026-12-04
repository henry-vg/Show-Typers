import json
import random
from itertools import islice

import pytest

from show_typers.config import TextOptions
from show_typers.dictionaries import (
    Dictionary,
    DictionaryRepository,
    InvalidDictionaryError,
    is_default_label,
    natural_key,
)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_list_all_returns_dictionaries_sorted_by_label(tmp_path):
    write_json(tmp_path / "pt.json", {"label": "português", "words": ["casa"]})
    write_json(tmp_path / "en.json", {"label": "English", "words": ["house"]})
    (tmp_path / "notes.txt").write_text("ignored\n", encoding="utf-8")

    assert DictionaryRepository(tmp_path).list_all() == [
        Dictionary(label="English", words=("house",)),
        Dictionary(label="português", words=("casa",)),
    ]


def test_list_all_sorts_by_group_or_label_then_default_then_label(tmp_path):
    write_json(tmp_path / "pt.json", {"group": "Portuguese", "label": "Default", "words": ["a"]})
    write_json(tmp_path / "pt1k.json", {"group": "Portuguese", "label": "1k", "words": ["b"]})
    write_json(tmp_path / "ru.json", {"label": "Russian", "words": ["c"]})
    write_json(tmp_path / "en.json", {"label": "English", "words": ["d"]})

    labels = [dictionary.label for dictionary in DictionaryRepository(tmp_path).list_all()]

    assert labels == ["English", "Default", "1k", "Russian"]


def test_list_all_sorts_numbers_in_names_by_value(tmp_path):
    for label in ("100k", "2k", "Default", "10k", "1k", "20k"):
        write_json(tmp_path / f"{label}.json", {"group": "Words", "label": label, "words": ["a"]})
    write_json(tmp_path / "top100.json", {"label": "Top 100", "words": ["a"]})
    write_json(tmp_path / "top20.json", {"label": "Top 20", "words": ["a"]})

    labels = [dictionary.label for dictionary in DictionaryRepository(tmp_path).list_all()]

    assert labels == ["Top 20", "Top 100", "Default", "1k", "2k", "10k", "20k", "100k"]


def test_natural_key_compares_digit_runs_by_value_and_text_ignoring_case():
    labels = ["b", "10k", "A", "2k", "a2", "a10"]

    assert sorted(labels, key=natural_key) == ["2k", "10k", "A", "a2", "a10", "b"]


@pytest.mark.parametrize(
    ("label", "expected"),
    [("default", True), (" DeFault ", True), ("Default 1k", False), ("1k", False)],
)
def test_is_default_label_ignores_case_and_surrounding_spaces(label, expected):
    assert is_default_label(label) is expected


def test_list_all_reads_normalized_group(tmp_path):
    write_json(tmp_path / "pt.json", {"group": " Portuguese ", "label": "1k", "words": ["a"]})

    assert DictionaryRepository(tmp_path).list_all()[0].group == "Portuguese"


def test_list_all_returns_empty_when_directory_is_missing(tmp_path):
    assert DictionaryRepository(tmp_path / "missing").list_all() == []


def test_list_all_ignores_unknown_keys(tmp_path):
    write_json(tmp_path / "en.json", {"label": "English", "words": ["house"], "future": 1})

    assert DictionaryRepository(tmp_path).list_all()[0].label == "English"


def test_list_all_normalizes_whitespace_and_composition(tmp_path):
    write_json(
        tmp_path / "pt.json",
        {"label": " Português ", "words": ["  ação ", "", "nicht   nur"]},
    )

    assert DictionaryRepository(tmp_path).list_all() == [
        Dictionary(label="Português", words=("ação", "nicht nur"))
    ]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        ("{not json", "unreadable JSON"),
        ("[]", "expected a JSON object"),
        ('{"words": ["a"]}', "'label' must be a non-empty string"),
        ('{"label": "  ", "words": ["a"]}', "'label' must be a non-empty string"),
        ('{"label": "A"}', "'words' must be a list of strings"),
        ('{"label": "A", "words": ["a", 1]}', "'words' must be a list of strings"),
        ('{"label": "A", "words": [" "]}', "'words' has no words"),
        ('{"label": "A", "words": ["a"], "group": " "}', "'group' must be a non-empty string"),
        ('{"label": "A", "words": ["a"], "group": 1}', "'group' must be a non-empty string"),
    ],
)
def test_list_all_rejects_invalid_dictionary(tmp_path, content, reason):
    (tmp_path / "broken.json").write_text(content, encoding="utf-8")

    with pytest.raises(InvalidDictionaryError, match=f"broken.json: {reason}"):
        DictionaryRepository(tmp_path).list_all()


def test_list_all_rejects_non_utf8_file(tmp_path):
    (tmp_path / "broken.json").write_bytes(b'{"label": "\xff"}')

    with pytest.raises(InvalidDictionaryError, match="unreadable JSON"):
        DictionaryRepository(tmp_path).list_all()


def test_dictionary_word_stream_applies_text_options():
    dictionary = Dictionary(label="Português", words=("Ação",))
    options = TextOptions(capitals=False, diacritics=False)

    words = list(islice(dictionary.word_stream(options, random.Random(1)), 3))

    assert words == ["acao", "acao", "acao"]
