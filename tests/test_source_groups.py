from show_typers.dictionaries import Dictionary
from show_typers.random_characters import RandomCharacters
from show_typers.source_groups import SourceEntry, entry_name, group_sources

ENGLISH = Dictionary("English", ("house",))
PT_1K = Dictionary("1k", ("casa",), group="Portuguese")
PT_DEFAULT = Dictionary("Default", ("tempo",), group="Portuguese")
RANDOM = RandomCharacters()


def test_entry_name_is_group_when_present():
    assert entry_name(PT_1K) == "Portuguese"


def test_entry_name_is_label_without_group():
    assert entry_name(ENGLISH) == "English"


def test_group_sources_keeps_ungrouped_sources_as_their_own_entries():
    assert group_sources([ENGLISH, RANDOM]) == [
        SourceEntry("English", (ENGLISH,), is_group=False),
        SourceEntry("Random", (RANDOM,), is_group=False),
    ]


def test_group_sources_joins_sources_of_same_group_at_first_position():
    assert group_sources([PT_1K, ENGLISH, PT_DEFAULT]) == [
        SourceEntry("Portuguese", (PT_1K, PT_DEFAULT), is_group=True),
        SourceEntry("English", (ENGLISH,), is_group=False),
    ]


def test_group_sources_keeps_single_source_group_as_group():
    assert group_sources([PT_1K]) == [SourceEntry("Portuguese", (PT_1K,), is_group=True)]
