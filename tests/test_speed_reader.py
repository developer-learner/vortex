"""What a reply says about its length and speed (AC-127)."""

from __future__ import annotations

import json

import pytest
from vortex.speed_reader import Said, read_line, read_reply


def test_a_piece_of_a_stream_counts_thinking_answer_and_tool_calls() -> None:
    delta = {"role": "assistant", "content": "four", "reasoning_content": "abc", "reasoning": "abc",
             "tool_calls": [{"index": 0, "id": "x1", "function": {"name": "f", "arguments": "{}"}}]}
    line = b"data: " + json.dumps({"choices": [{"delta": delta, "finish_reason": None}]}).encode()
    assert read_line(line) == Said(chars=9)
    assert read_line(line + b"\r").chars == 9


def test_the_engines_own_figures_are_read() -> None:
    timings = {"predicted_n": 40, "predicted_ms": 160.0}
    last = {"choices": [{"delta": {}, "finish_reason": "length"}], "timings": timings}
    assert read_reply(json.dumps(last)) == Said(tokens=40, seconds=0.16, ended=True)
    usage = {"choices": [], "usage": {"completion_tokens": 7}}
    assert read_reply(json.dumps(usage)) == Said(tokens=7)
    whole = {"choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}], "timings": timings}
    assert read_reply(json.dumps(whole)) == Said(chars=5, tokens=40, seconds=0.16, ended=True)


def test_the_end_of_a_stream_is_seen() -> None:
    assert read_line(b"data: [DONE]") == Said(ended=True)


@pytest.mark.parametrize("line", [
    b"", b": keepalive", b"event: x", b"data: {", b"data: 3", b"data: []", b"data: \xff\xfe",
    b'data: {"choices": 5, "usage": 3, "timings": "x"}', b'data: {"choices": [null, {"delta": 4}]}',
    b'data: {"usage": {"completion_tokens": true}}', b'data: {"timings": {"predicted_n": 5}}',
    b"data: " + b"[" * 100_000,
])
def test_anything_else_says_nothing(line: bytes) -> None:
    assert read_line(line) == Said()
