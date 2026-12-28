"""Reads from a model's reply how much it wrote and how fast the engine says it was."""

from __future__ import annotations

import json
from typing import NamedTuple


class Said(NamedTuple):
    """Zero means the reply did not say. `tokens` and `seconds` are the engine's own figures."""

    chars: int = 0
    tokens: float = 0.0
    seconds: float = 0.0
    ended: bool = False


def _number(data: object, key: str) -> float:
    value = data.get(key) if isinstance(data, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    return max(float(value), 0.0)


def _length(part: object) -> int:
    """Characters written in a delta or a message: thinking, answer and tool calls."""
    if isinstance(part, str):
        return len(part)
    if isinstance(part, list):
        return sum(_length(item) for item in part)
    if not isinstance(part, dict):
        return 0
    thinking = part.get("reasoning_content") or part.get("reasoning")
    keys = ("content", "text", "tool_calls", "function", "arguments")
    return _length(thinking) + sum(_length(part.get(key)) for key in keys)


def read_reply(raw: bytes | str) -> Said:
    """One JSON reply: a whole answer or one piece of a streamed answer."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return Said()
    if not isinstance(data, dict):
        return Said()
    listed = data.get("choices")
    choices = [c for c in listed if isinstance(c, dict)] if isinstance(listed, list) else []
    timings = data.get("timings")
    seconds = _number(timings, "predicted_ms") / 1000
    counted = _number(timings, "predicted_n") if seconds else 0.0
    return Said(
        chars=sum(_length(c.get("delta") or c.get("message")) for c in choices),
        tokens=counted or _number(data.get("usage"), "completion_tokens"),
        seconds=seconds if counted else 0.0,
        ended=any(c.get("finish_reason") for c in choices),
    )


def read_line(line: bytes) -> Said:
    """One line of a streamed answer; lines that carry no answer say nothing."""
    if not line.startswith(b"data:"):
        return Said()
    body = line[5:].strip()
    return Said(ended=True) if body.strip(b"[]") == b"DONE" else read_reply(body)