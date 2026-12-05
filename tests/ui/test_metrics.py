import pytest

from show_typers.consistency import Consistency
from show_typers.limits import LimitMode
from show_typers.round_result import RoundResult
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.ui.metrics import METRICS, TIME, metrics_for

RESULT = RoundResult(
    SessionStats(72.25, 80.0, 98.0, CharacterCounts(245, 3, 0, 1), 15.0), Consistency(84.2, 70.1)
)


def test_metrics_format_every_value_of_a_round():
    assert [(metric.label, metric.format(RESULT)) for metric in METRICS] == [
        ("words per minute", "72.2"),
        ("raw", "80.0"),
        ("accuracy", "98.0%"),
        ("consistency", "84.2% (key 70.1%)"),
        ("correct/incorrect/extra/missed", "245/3/0/1"),
    ]


def test_time_formats_elapsed_seconds():
    assert TIME.format(RESULT) == "15.0s"


@pytest.mark.parametrize(
    ("mode", "expected"), [(LimitMode.WORDS, (*METRICS, TIME)), (LimitMode.TIME, METRICS)]
)
def test_metrics_for_adds_time_only_in_words_mode(mode, expected):
    assert metrics_for(mode) == expected
