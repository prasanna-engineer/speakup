"""Tests for the Gemini provider. Gemini is replaced with fakes; no real calls are made."""

import json
from types import SimpleNamespace

import pytest

from app import ai, gemini
from app.config import settings
from app.schemas import SentenceCheck
from app.tutor_tools import TOOL_DEFINITIONS


@pytest.fixture
def gemini_on(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "fake-key")


def fake_response(text=None, calls=None, parts=None):
    content = SimpleNamespace(parts=parts or [])
    return SimpleNamespace(text=text, function_calls=calls or [], candidates=[SimpleNamespace(content=content)])


def test_gemini_is_a_configured_provider(gemini_on):
    assert ai.is_configured()


def test_check_sentence_uses_gemini_structured_output(gemini_on, monkeypatch):
    answer = SentenceCheck(is_correct=False, corrected_sentence="She goes.", mistakes=[], tip="Add -s.")
    monkeypatch.setattr(gemini, "_call", lambda config, contents: fake_response(text=answer.model_dump_json()))
    result = ai.check_sentence("She go.", "A1")
    assert result.corrected_sentence == "She goes."


def test_gemini_bad_json_becomes_friendly_error(gemini_on, monkeypatch):
    monkeypatch.setattr(gemini, "_call", lambda config, contents: fake_response(text="not json"))
    with pytest.raises(ai.AIError):
        ai.check_sentence("She go.", "A1")


def test_gemini_quota_error_is_friendly(gemini_on, monkeypatch):
    def quota(config, contents):
        raise RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded")
    # _call turns SDK errors into GeminiError, so we fake the SDK client underneath it
    monkeypatch.setattr(gemini, "client", lambda: SimpleNamespace(models=SimpleNamespace(generate_content=quota)))
    with pytest.raises(ai.AIError, match="free Gemini limit"):
        ai.check_sentence("She go.", "A1")


def test_tool_declarations_built_from_real_tools():
    tools = gemini._declarations(TOOL_DEFINITIONS)
    names = [d.name for d in tools[0].function_declarations]
    assert names == [t["name"] for t in TOOL_DEFINITIONS]


def test_tutor_runs_a_tool_then_answers(gemini_on, monkeypatch):
    call = SimpleNamespace(name="list_grammar_lessons", args={})
    replies = [
        fake_response(calls=[call], parts=[]),
        fake_response(text="Start with **Present simple**."),
    ]
    monkeypatch.setattr(gemini, "_call", lambda config, contents: replies.pop(0))
    ran = []

    def run_tool(name, tool_input):
        ran.append(name)
        return json.dumps({"lessons": []}), False

    new_messages, reply, used = ai.run_tutor([], "What now?", run_tool)
    assert ran == ["list_grammar_lessons"] and used == ["list_grammar_lessons"]
    assert reply == "Start with **Present simple**."
    # Saved in Claude's format, as text blocks
    assert new_messages[1] == {"role": "assistant", "content": [{"type": "text", "text": reply}]}
