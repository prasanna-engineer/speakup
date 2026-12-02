"""
pronunciation.py — Score a read-aloud attempt.

HOW IT WORKS
  1. The browser's speech recogniser listens and turns your voice into text
     (the "transcript"), e.g. "i think this is the turd time this month".
  2. We line up the words you were asked to read with the words it heard,
     using Python's built-in difflib (the same idea as "track changes").
  3. Each target word is marked:
        correct → heard exactly
        wrong   → something else was heard in its place (we show what)
        missed  → nothing was heard for it
  4. Score = correct words ÷ target words × 100.

HONEST LIMITATION
  This checks whether a speech recogniser UNDERSTOOD each word. That is a
  good everyday signal ("would a listener understand me?"), but it is not a
  detailed sound-by-sound pronunciation analysis. AWS Transcribe or a
  dedicated pronunciation API could go deeper later.

Pure Python, no database, no web: easy to test (see tests/test_pronunciation.py).
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass
class WordScore:
    word: str                # The word as written in the sentence (with its punctuation)
    status: str              # "correct", "wrong" or "missed"
    heard: str | None = None  # For "wrong": what the recogniser heard instead


def normalize_word(token: str) -> str:
    """ "Hello," → "hello"   "Don’t" → "don't"   "o'clock." → "o'clock" """
    token = token.lower().replace("’", "'")
    # Keep only letters, digits and apostrophes inside the word.
    return re.sub(r"[^a-z0-9']", "", token).strip("'")


def _words(text: str) -> list[str]:
    # Split on spaces, normalise each piece, and drop pieces that become empty (like "—").
    return [w for w in (normalize_word(t) for t in text.split()) if w]


def score_attempt(target: str, transcript: str) -> tuple[int, list[WordScore]]:
    """Compare the sentence to what was heard. Returns (score 0–100, one WordScore per target word)."""
    # Keep the original tokens for display, but compare using normalised words.
    display = [t for t in target.split() if normalize_word(t)]
    expected = [normalize_word(t) for t in display]
    heard = _words(transcript)

    results: list[WordScore] = []
    # get_opcodes() describes how to turn `expected` into `heard`, as a list of steps:
    #   ("equal", i1, i2, j1, j2)   expected[i1:i2] == heard[j1:j2]
    #   ("replace", ...)            expected[i1:i2] was heard as heard[j1:j2]
    #   ("delete", ...)             expected[i1:i2] was not heard at all
    #   ("insert", ...)             extra words were heard (we ignore these)
    matcher = SequenceMatcher(a=expected, b=heard, autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            results += [WordScore(display[i], "correct") for i in range(i1, i2)]
        elif op == "replace":
            heard_text = " ".join(heard[j1:j2])
            results += [WordScore(display[i], "wrong", heard_text) for i in range(i1, i2)]
        elif op == "delete":
            results += [WordScore(display[i], "missed") for i in range(i1, i2)]

    correct = sum(1 for r in results if r.status == "correct")
    score = round(100 * correct / len(expected)) if expected else 0
    return score, results
