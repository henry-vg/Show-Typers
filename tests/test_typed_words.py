from show_typers.typed_words import TypedWords


def typed(*chars):
    words = TypedWords()
    for char in chars:
        if char == " ":
            words.commit()
        else:
            words.add_char(char)
    return words


def test_typed_words_starts_empty():
    words = TypedWords()

    assert words.committed == []
    assert words.current == ""
    assert words.current_index == 0


def test_add_char_extends_current_word():
    assert typed("a", "b").current == "ab"


def test_commit_closes_current_word():
    words = typed("a", "b", " ")

    assert words.committed == ["ab"]
    assert words.current == ""
    assert words.current_index == 1


def test_text_at_returns_committed_current_and_future_words():
    words = typed("a", " ", "b")

    assert [words.text_at(index) for index in range(3)] == ["a", "b", ""]


def test_backspace_deletes_last_char_of_current_word():
    words = typed("a", " ", "b", "c")
    words.backspace()

    assert words.current == "b"
    assert words.committed == ["a"]


def test_backspace_reopens_previous_word_when_current_is_empty():
    words = typed("a", "b", " ")
    words.backspace()

    assert words.current == "ab"
    assert words.committed == []


def test_backspace_does_nothing_without_text():
    words = TypedWords()
    words.backspace()

    assert words.current == ""
    assert words.committed == []
