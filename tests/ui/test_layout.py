from show_typers.ui.layout import (
    GhostState,
    overlay_ghost,
    scroll_start,
    visible_window,
    wrap_lines,
)
from show_typers.word_comparison import CharState, compare_word


def test_wrap_lines_breaks_when_word_and_space_exceed_width():
    assert wrap_lines([3, 3, 3, 3], max_width=7) == [[0, 1], [2, 3]]


def test_wrap_lines_keeps_word_wider_than_line_alone():
    assert wrap_lines([10, 2], max_width=5) == [[0], [1]]


def test_wrap_lines_uses_gap_between_items():
    assert wrap_lines([3, 3, 3], max_width=10, gap=4) == [[0, 1], [2]]


def test_wrap_lines_returns_single_empty_line_without_words():
    assert wrap_lines([], max_width=5) == [[]]


def test_visible_window_starts_at_first_line_while_on_first_line():
    lines = [[0], [1], [2], [3]]

    assert visible_window(lines, current_index=0, line_count=3) == [[0], [1], [2]]


def test_visible_window_keeps_current_line_second():
    lines = [[0], [1], [2], [3], [4]]

    assert visible_window(lines, current_index=2, line_count=3) == [[1], [2], [3]]


def test_visible_window_falls_back_to_start_when_index_is_not_laid_out():
    lines = [[0], [1]]

    assert visible_window(lines, current_index=9, line_count=1) == [[0]]


def test_overlay_ghost_marks_pending_chars_typed_by_ghost():
    cells = compare_word("abcd", "", committed=False)

    assert overlay_ghost(cells, "abcd", "axc") == [
        ("a", GhostState.TYPED),
        ("b", GhostState.INCORRECT),
        ("c", GhostState.TYPED),
        ("d", CharState.PENDING),
    ]


def test_overlay_ghost_keeps_chars_already_typed_by_user():
    cells = compare_word("abc", "ax", committed=False)

    assert overlay_ghost(cells, "abc", "abc") == [
        ("a", CharState.CORRECT),
        ("b", CharState.INCORRECT),
        ("c", GhostState.TYPED),
    ]


def test_overlay_ghost_keeps_missed_and_extra_chars():
    cells = compare_word("ab", "a", committed=True) + [("x", CharState.EXTRA)]

    assert overlay_ghost(cells, "ab", "abx") == cells


def test_scroll_start_keeps_start_while_selection_is_visible():
    assert scroll_start(2, visible=3, count=10, selected=4) == 2


def test_scroll_start_scrolls_up_to_selection():
    assert scroll_start(5, visible=3, count=10, selected=1) == 1


def test_scroll_start_scrolls_down_to_selection():
    assert scroll_start(0, visible=3, count=10, selected=6) == 4


def test_scroll_start_avoids_empty_space_at_the_end():
    assert scroll_start(9, visible=3, count=10) == 7


def test_scroll_start_is_zero_when_everything_fits():
    assert scroll_start(4, visible=10, count=5) == 0
