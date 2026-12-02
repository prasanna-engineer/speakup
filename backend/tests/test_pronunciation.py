"""Tests for the read-aloud scoring maths (pure Python, no database)."""

from app.pronunciation import normalize_word, score_attempt


def statuses(words):
    return [(w.word, w.status) for w in words]


def test_normalize_word_strips_punctuation_and_case():
    assert normalize_word("Hello,") == "hello"
    assert normalize_word("Don’t") == "don't"
    assert normalize_word("o'clock.") == "o'clock"


def test_perfect_reading_scores_100_even_without_punctuation():
    score, words = score_attempt("Good morning, how are you?", "good morning how are you")
    assert score == 100
    assert all(w.status == "correct" for w in words)
    assert [w.word for w in words] == ["Good", "morning,", "how", "are", "you?"]  # Original text kept for display


def test_wrong_word_shows_what_was_heard():
    score, words = score_attempt("This is the third time.", "this is the turd time")
    assert score == 80  # 4 of 5 words
    assert statuses(words)[3] == ("third", "wrong")
    assert words[3].heard == "turd"


def test_missed_words():
    score, words = score_attempt("I would like a cup of tea.", "I like a cup of tea")
    assert statuses(words)[1] == ("would", "missed")
    assert score == 86  # 6 of 7, rounded


def test_extra_words_do_not_lower_the_score():
    score, _ = score_attempt("I like tea.", "um I really like tea")
    assert score == 100


def test_nothing_heard_scores_zero():
    score, words = score_attempt("Hello there.", "")
    assert score == 0
    assert all(w.status == "missed" for w in words)
