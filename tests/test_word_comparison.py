from show_typers.word_comparison import CharState, compare_word


def test_compare_word_marks_pending_chars_of_untyped_word():
    assert compare_word("ab", "", committed=False) == [
        ("a", CharState.PENDING),
        ("b", CharState.PENDING),
    ]


def test_compare_word_marks_correct_and_incorrect_chars_with_expected_char():
    assert compare_word("abc", "axc", committed=False) == [
        ("a", CharState.CORRECT),
        ("b", CharState.INCORRECT),
        ("c", CharState.CORRECT),
    ]


def test_compare_word_marks_extra_chars_with_typed_char():
    assert compare_word("ab", "abxy", committed=False) == [
        ("a", CharState.CORRECT),
        ("b", CharState.CORRECT),
        ("x", CharState.EXTRA),
        ("y", CharState.EXTRA),
    ]


def test_compare_word_marks_untyped_chars_of_committed_word_as_missed():
    assert compare_word("abc", "a", committed=True) == [
        ("a", CharState.CORRECT),
        ("b", CharState.MISSED),
        ("c", CharState.MISSED),
    ]
