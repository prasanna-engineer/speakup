"""
lessons.py — How each exercise kind on the learning path is SHOWN and CHECKED.

Every exercise has a `kind` and a `data` dict:

  kind          what the learner does                         data
  -----------   -------------------------------------------   -------------------------------------
  choice        pick the right option                          prompt, options, answer, explanation
  fill          type the missing word(s)                       prompt, answer ("a|b" = both OK), explanation
  build         tap word tiles to build a sentence             prompt, tiles, extra (wrong tiles), answer
  match         pair items on the left with the right          pairs: [[left, right], ...]
  listen        hear a sentence, pick what you heard           audio, options, answer
  listen_type   hear a sentence, type it                       audio
  speak         read a sentence aloud (microphone)             text

Two functions do all the work:
  public_view(exercise) → what the browser may see (NO answers, tiles shuffled)
  check(exercise, answer) → was it right? + the right answer + an explanation

Pure Python, no database: easy to test (see tests/test_path.py).
"""

import random
from dataclasses import dataclass, field

from app.pronunciation import normalize_word, score_attempt
from app.routers.grammar import normalize as normalize_text

LISTEN_TYPE_PASS = 80  # % of words needed to count "listen and type" as correct
SPEAK_PASS = 70        # Speech recognition makes mistakes, so speaking passes a bit lower


@dataclass
class CheckResult:
    correct: bool
    correct_answer: str        # Shown after answering
    explanation: str = ""
    score: int | None = None   # For listen_type and speak: % of words right
    words: list[dict] = field(default_factory=list)  # For listen_type and speak: word-by-word colours


def _words(text: str) -> list[str]:
    """ "I'd like a glass of water." → ["i'd", "like", "a", "glass", "of", "water"] """
    return [w for w in (normalize_word(t) for t in text.split()) if w]


def public_view(kind: str, data: dict) -> dict:
    """What the browser is allowed to see for one exercise."""
    if kind in ("choice", "fill"):
        return {"prompt": data["prompt"], "options": data.get("options", [])}
    if kind == "build":
        tiles = data["tiles"] + data.get("extra", [])
        return {"prompt": data.get("prompt", "Put the words in order."), "tiles": random.sample(tiles, len(tiles))}
    if kind == "match":
        left = [p[0] for p in data["pairs"]]
        right = [p[1] for p in data["pairs"]]
        # Shuffle both sides separately, so their order gives nothing away.
        return {"prompt": "Match the pairs.", "left": random.sample(left, len(left)), "right": random.sample(right, len(right))}
    if kind == "listen":
        # The browser needs the sentence to speak it. It's practice, so that's fine.
        return {"prompt": "What did you hear?", "audio": data["audio"], "options": random.sample(data["options"], len(data["options"]))}
    if kind == "listen_type":
        return {"prompt": "Type what you hear.", "audio": data["audio"]}
    if kind == "speak":
        return {"prompt": "Say this sentence.", "text": data["text"]}
    raise ValueError(f"Unknown exercise kind: {kind}")


def check(kind: str, data: dict, answer) -> CheckResult:
    """Mark one answer. `answer` is a string, except for match (a list of [left, right] pairs)."""
    explanation = data.get("explanation", "")

    if kind in ("choice", "listen"):
        return CheckResult(normalize_text(str(answer)) == normalize_text(data["answer"]), data["answer"], explanation)

    if kind == "fill":
        accepted = data["answer"].split("|")
        ok = normalize_text(str(answer)) in {normalize_text(a) for a in accepted}
        return CheckResult(ok, accepted[0], explanation)

    if kind == "build":
        # Compare words only, so punctuation and capital letters don't matter.
        return CheckResult(_words(str(answer)) == _words(data["answer"]), data["answer"], explanation)

    if kind == "match":
        right_pairs = {(left, right) for left, right in data["pairs"]}
        try:
            given = {(str(p[0]), str(p[1])) for p in answer}
        except (TypeError, IndexError):  # Not a list of pairs at all
            given = set()
        correct_text = " · ".join(f"{left} → {right}" for left, right in data["pairs"])
        return CheckResult(given == right_pairs, correct_text, explanation)

    if kind in ("listen_type", "speak"):
        target = data["audio"] if kind == "listen_type" else data["text"]
        score, words = score_attempt(target, str(answer))
        passed = score >= (LISTEN_TYPE_PASS if kind == "listen_type" else SPEAK_PASS)
        return CheckResult(
            passed, target, explanation, score=score,
            words=[{"word": w.word, "status": w.status, "heard": w.heard} for w in words],
        )

    raise ValueError(f"Unknown exercise kind: {kind}")
