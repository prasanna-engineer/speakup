"""
srs.py — Spaced Repetition (the SM-2 algorithm, used by Anki and SuperMemo).

THE IDEA
  You forget new words quickly. If you review a word just before you would
  forget it, you remember it longer each time. So:
    - a word you know well → see it again much later (6 days, 15 days, 40 days...)
    - a word you forgot   → see it again tomorrow

THE NUMBERS WE TRACK PER WORD
  repetitions    how many times in a row you remembered it
  interval_days  how many days until the next review
  ease_factor    how "easy" the word is for you (starts at 2.5, never below 1.3).
                 The next interval = previous interval × ease_factor.

QUALITY (your answer, 0–5)
  0–2 = forgot   3 = hard   4 = good   5 = easy

This file is pure math: no database, no web. That makes it easy to test (see tests/test_srs.py).
"""

from dataclasses import dataclass

MIN_EASE = 1.3


@dataclass
class SrsState:
    ease_factor: float = 2.5
    interval_days: int = 0
    repetitions: int = 0


def review(state: SrsState, quality: int) -> SrsState:
    """Given the current state and how well you answered, return the new state."""
    if not 0 <= quality <= 5:
        raise ValueError("quality must be between 0 and 5")

    if quality < 3:
        # Forgot → start the streak again and review tomorrow.
        repetitions = 0
        interval = 1
    else:
        # Remembered → the gap grows.
        if state.repetitions == 0:
            interval = 1  # 1st success: tomorrow
        elif state.repetitions == 1:
            interval = 6  # 2nd success: in 6 days
        else:
            interval = round(state.interval_days * state.ease_factor)  # Then keep multiplying
        repetitions = state.repetitions + 1

    # SM-2's formula: easy answers raise ease a bit, hard answers lower it.
    # quality 5 → +0.10, 4 → 0, 3 → −0.14, 0 → −0.80
    ease = state.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    ease = max(MIN_EASE, round(ease, 2))

    return SrsState(ease_factor=ease, interval_days=interval, repetitions=repetitions)
