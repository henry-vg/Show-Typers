from show_typers.config import SessionConfig, TextOptions
from show_typers.dictionaries import Dictionary
from show_typers.limits import TimeLimit


def test_text_options_defaults_keep_dictionary_text_without_extras():
    assert TextOptions() == TextOptions(
        punctuation=False, numbers=False, symbols=False, capitals=False, diacritics=True
    )


def test_session_config_title_combines_word_source_label_and_limit():
    config = SessionConfig(
        word_source=Dictionary("English", ("a",)), limit=TimeLimit(30), text_options=TextOptions()
    )

    assert config.title == "English · 30s"


def test_session_config_title_includes_group():
    config = SessionConfig(
        word_source=Dictionary("1k", ("a",), group="Portuguese"),
        limit=TimeLimit(30),
        text_options=TextOptions(),
    )

    assert config.title == "Portuguese · 1k · 30s"
