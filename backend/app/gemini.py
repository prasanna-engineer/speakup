"""
gemini.py — Google Gemini, as an alternative to Claude (free tier available).

Used when AI_PROVIDER=gemini. ai.py calls these functions; the rest of the app
never knows which AI is answering.

Differences from Claude that this file handles:
  - Structured answers: we ask for JSON that matches a Pydantic class, then parse it.
  - Tools: our Claude-style tool definitions are passed to Gemini as function declarations.
  - Chat history: we store conversations in Claude's format. Gemini answers are saved
    as plain text; tool calls happen inside one turn and aren't stored.
"""

import json
import logging

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.config import settings

log = logging.getLogger(__name__)


class GeminiError(Exception):
    """Gemini failed. The message is safe to show to users."""


_client_instance = None


def client() -> genai.Client:
    global _client_instance
    if _client_instance is None:
        _client_instance = genai.Client(api_key=settings.gemini_api_key)
    return _client_instance


def _call(config: types.GenerateContentConfig, contents):
    try:
        return client().models.generate_content(model=settings.gemini_model, contents=contents, config=config)
    except Exception as e:  # The SDK raises several error types; all become one friendly message
        log.error("Gemini error: %s", e)
        message = str(e).lower()
        if "api key" in message or "permission" in message or "401" in message or "403" in message:
            raise GeminiError("The Gemini key is wrong or missing. Ask the admin to check the settings.") from e
        if "quota" in message or "429" in message or "resource_exhausted" in message:
            raise GeminiError("The free Gemini limit has been reached for now. Please try again later.") from e
        raise GeminiError("The AI had a problem. Please try again.") from e


def structured(system: str, user_text: str, schema: type[BaseModel], effort_hint: str = ""):
    """Ask for an answer shaped like `schema` and return a validated object."""
    response = _call(
        types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema.model_json_schema(),
        ),
        user_text,
    )
    try:
        return schema.model_validate_json(response.text)
    except Exception as e:  # Bad JSON or wrong shape
        log.error("Gemini gave invalid JSON: %s", e)
        raise GeminiError("The AI gave an unexpected answer. Please try again.") from e


def text(system: str, contents: list[dict]) -> str:
    """contents = [{"role": "user"|"model", "text": "..."}, ...]. Returns the reply text."""
    response = _call(
        types.GenerateContentConfig(system_instruction=system),
        [types.Content(role=m["role"], parts=[types.Part(text=m["text"])]) for m in contents],
    )
    reply = (response.text or "").strip()
    if not reply:
        raise GeminiError("The AI didn't reply. Please try again.")
    return reply


def _declarations(tool_defs: list[dict]) -> list[types.Tool]:
    """Turn our Claude-style tool definitions into Gemini function declarations."""
    decls = []
    for t in tool_defs:
        schema = {k: v for k, v in t["input_schema"].items() if k != "additionalProperties"}
        decls.append(types.FunctionDeclaration(name=t["name"], description=t["description"], parameters_json_schema=schema))
    return [types.Tool(function_declarations=decls)]


def tutor_turn(system: str, history: list[dict], user_text: str, tool_defs: list[dict], run_tool, max_steps: int):
    """
    One tutor turn with tools. Returns (reply text, tool names used).
    run_tool(name, input) -> (result_text, is_error), same as the Claude version.
    """
    contents = [types.Content(role=m["role"], parts=[types.Part(text=m["text"])]) for m in history]
    contents.append(types.Content(role="user", parts=[types.Part(text=user_text)]))
    tools_used: list[str] = []
    config = types.GenerateContentConfig(
        system_instruction=system,
        tools=_declarations(tool_defs),
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),  # We run tools ourselves
    )

    for step in range(max_steps + 1):
        if step == max_steps:  # Out of steps: stop offering tools so Gemini must answer
            config.tools = None
        response = _call(config, contents)
        calls = response.function_calls or []
        if not calls:
            reply = (response.text or "").strip()
            if not reply:
                raise GeminiError("The tutor didn't reply. Please try again.")
            return reply, tools_used

        contents.append(response.candidates[0].content)  # Keep Gemini's own request in the chat
        results = []
        for call in calls:
            tools_used.append(call.name)
            output, is_error = run_tool(call.name, dict(call.args or {}))
            payload = json.loads(output) if not is_error else {"error": output}
            results.append(types.Part.from_function_response(name=call.name, response=payload))
        contents.append(types.Content(role="user", parts=results))

    raise GeminiError("The tutor got stuck. Please try asking in a different way.")
