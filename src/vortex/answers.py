"""Utilities for extracting and cleaning answers from LLM API responses."""

from __future__ import annotations

import re

from fastapi.responses import JSONResponse

_LONE_END = re.compile(r"^[ \t]*</think>[ \t]*$", re.MULTILINE)


def _without_thinking(text: str) -> str:
    """Strip <think>…</think> blocks and stray closing tags from text."""
    if text.lstrip().startswith("<think>"):
        return text.partition("</think>")[2].lstrip()
    match = _LONE_END.search(text)
    if match is None:
        return text
    before = text[: match.start()]
    if "<think>" in before:
        return text
    return text[match.end() :].lstrip()


def clean_answer(data: dict[str, object]) -> str | None:
    """Clean choice contents in *data* in place.

    Returns ``None`` when a usable answer exists, ``"cut_off"`` when the
    model hit the length limit, or ``"blank"`` otherwise.
    """
    choices_raw = data.get("choices")
    has_length_finish = False

    if not isinstance(choices_raw, list):
        return "blank"

    found_answer = False

    for item in choices_raw:
        if not isinstance(item, dict):
            continue

        finish_reason = item.get("finish_reason")
        if isinstance(finish_reason, str) and finish_reason == "length":
            has_length_finish = True

        message = item.get("message")
        if not isinstance(message, dict):
            continue

        reasoning = message.get("reasoning_content") or message.get("reasoning")
        content = message.get("content")
        if isinstance(content, str) and not reasoning:
            cleaned = _without_thinking(content)
            message["content"] = cleaned
            content = cleaned

        is_text_answer = isinstance(content, str) and bool(content.strip())
        is_list_answer = isinstance(content, list) and len(content) > 0
        has_tool_or_refusal = bool(
            message.get("tool_calls") or message.get("function_call") or message.get("refusal")
        )
        if is_text_answer or is_list_answer or has_tool_or_refusal:
            found_answer = True

    if found_answer:
        return None
    if has_length_finish:
        return "cut_off"
    return "blank"


def failure(
    status: int, code: str, message: str, detail: str
) -> JSONResponse:
    """Build a structured error ``JSONResponse``."""
    return JSONResponse(
        status_code=status,
        content={
            "detail": detail,
            "error": {
                "message": message,
                "type": "vortex_error",
                "code": code,
            },
        },
    )