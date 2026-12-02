"""Tests for the spaced repetition math. Run all tests with:  pytest"""

import pytest

from app.srs import MIN_EASE, SrsState, review


def test_first_correct_answer_reviews_tomorrow():
    new = review(SrsState(), quality=4)
    assert new.interval_days == 1
    assert new.repetitions == 1


def test_intervals_grow_1_then_6_then_multiply():
    s = review(SrsState(), 4)  # 1 day
    s = review(s, 4)           # 6 days
    s = review(s, 4)           # 6 × 2.5 = 15 days
    assert s.interval_days == 15


def test_forgetting_resets_to_tomorrow():
    s = SrsState(ease_factor=2.5, interval_days=15, repetitions=3)
    new = review(s, quality=1)
    assert new.interval_days == 1
    assert new.repetitions == 0
    assert new.ease_factor < 2.5  # The word became "harder"


def test_ease_never_drops_below_minimum():
    s = SrsState(ease_factor=MIN_EASE)
    assert review(s, 0).ease_factor == MIN_EASE


def test_invalid_quality_is_rejected():
    with pytest.raises(ValueError):
        review(SrsState(), 6)
