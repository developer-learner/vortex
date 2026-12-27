"""AC-111 to AC-113: a clean answer, a missing answer, one shape for failures."""

from __future__ import annotations

import json

import pytest
from vortex.answers import clean_answer, failure


def _reply(message: dict[str, object], finish: str = "stop") -> dict[str, object]:
    return {"id": "x", "choices": [{"index": 0, "message": message, "finish_reason": finish}]}


def _content(data: dict[str, object]) -> object:
    return data["choices"][0]["message"]["content"]  # type: ignore[index]


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("<think>secret plan</think>\n\nblue", "blue"),
        ("\n <think>\nsecret\n</think>\nblue\n", "blue\n"),
        ("secret plan\n</think>\n\nblue", "blue"),
        ("<think></think>blue", "blue"),
    ],
)
def test_thinking_is_taken_out_of_the_answer(raw: str, clean: str) -> None:
    """AC-111"""
    data = _reply({"role": "assistant", "content": raw})
    assert clean_answer(data) is None
    assert _content(data) == clean


@pytest.mark.parametrize(
    "text",
    [
        "blue",
        "  blue\n",
        "End the block with `</think>` and go on.",
        "Models write <think> first, then\n</think>\nafter it.",
    ],
)
def test_an_ordinary_answer_is_not_changed(text: str) -> None:
    """AC-111"""
    data = _reply({"role": "assistant", "content": text})
    assert clean_answer(data) is None
    assert _content(data) == text


def test_an_answer_with_separate_thinking_is_not_changed() -> None:
    """AC-111"""
    for field in ("reasoning_content", "reasoning"):
        message = {"role": "assistant", "content": "<think>is a tag</think>", field: "hm"}
        data = _reply(dict(message))
        assert clean_answer(data) is None
        assert data == _reply(message)


@pytest.mark.parametrize("content", [None, "", " \n", "<think>only thinking</think>\n", "<think>never ended"])
def test_no_answer_is_reported_with_its_cause(content: str | None) -> None:
    """AC-112"""
    message = {"role": "assistant", "content": content}
    assert clean_answer(_reply(dict(message))) == "blank"
    assert clean_answer(_reply(dict(message), "length")) == "cut_off"


@pytest.mark.parametrize("data", [{}, {"choices": []}, {"choices": None}, {"choices": ["x"]}, {"choices": [{"text": 1}]}])
def test_a_reply_without_a_message_is_blank(data: dict[str, object]) -> None:
    """AC-112"""
    assert clean_answer(data) == "blank"


@pytest.mark.parametrize(
    "message",
    [
        {"content": None, "tool_calls": [{"id": "1", "function": {"name": "f", "arguments": "{}"}}]},
        {"content": "", "function_call": {"name": "f", "arguments": "{}"}},
        {"content": None, "refusal": "I can't help with that."},
        {"content": [{"type": "text", "text": "blue"}]},
    ],
)
def test_a_tool_call_a_refusal_and_parts_are_answers(message: dict[str, object]) -> None:
    """AC-112"""
    data = _reply(dict(message))
    assert clean_answer(data) is None
    assert data == _reply(message)


def test_one_good_choice_is_enough_and_every_choice_is_cleaned() -> None:
    """AC-111, AC-112"""
    data: dict[str, object] = {
        "choices": [
            {"message": {"content": ""}, "finish_reason": "length"},
            {"message": {"content": "<think>a</think>one"}},
            {"message": {"content": "<think>b</think>two"}},
        ]
    }
    assert clean_answer(data) is None
    assert [c["message"]["content"] for c in data["choices"]] == ["", "one", "two"]  # type: ignore[union-attr]


def test_a_failure_has_one_shape() -> None:
    """AC-113"""
    reply = failure(503, "no_model_loaded", "No model is loaded in Vortex.", "no_model_loaded")
    assert reply.status_code == 503
    assert json.loads(bytes(reply.body)) == {
        "detail": "no_model_loaded",
        "error": {
            "message": "No model is loaded in Vortex.",
            "type": "vortex_error",
            "code": "no_model_loaded",
        },
    }
