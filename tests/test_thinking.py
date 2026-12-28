"""What the thinking switch adds to a request, and how it is remembered (AC-134 to AC-136)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from vortex.thinking import ThinkingStore, with_thinking

ASK: dict[str, object] = {"model": "m1", "messages": [{"role": "user", "content": "hi"}]}


def test_off_asks_the_model_not_to_think() -> None:
    body = copy.deepcopy(ASK)
    assert with_thinking(body, False) == {
        **ASK, "chat_template_kwargs": {"enable_thinking": False}, "thinking_budget": 0}
    assert body == ASK, "the request that came in is never changed"


def test_on_asks_the_model_to_think() -> None:
    body = copy.deepcopy(ASK)
    assert with_thinking(body, True) == {**ASK, "chat_template_kwargs": {"enable_thinking": True}}
    assert body == ASK, "the request that came in is never changed"


@pytest.mark.parametrize("on", [True, False])
def test_the_other_template_settings_stay(on: bool) -> None:
    body = {**ASK, "chat_template_kwargs": {"tone": "short"}}
    before = copy.deepcopy(body)
    assert with_thinking(body, on)["chat_template_kwargs"] == {"tone": "short", "enable_thinking": on}
    assert body == before, "the settings that came in are never changed"


@pytest.mark.parametrize("own", [
    {"enable_thinking": True}, {"enable_thinking": False}, {"reasoning_effort": "high"}, {"reasoning_effort": "none"},
    {"reasoning": {"effort": "low"}}, {"thinking": {"type": "enabled"}}, {"thinking_budget": 0},
    {"thinking_token_budget": 300}, {"chat_template_kwargs": {"enable_thinking": True}},
    {"chat_template_kwargs": {"reasoning_effort": "low"}}, {"chat_template_kwargs": {"thinking_budget": 9}},
    {"chat_template_kwargs": "not an object"}, {"chat_template_kwargs": ["enable_thinking"]},
])
def test_the_request_that_says_something_itself_wins(own: dict[str, object]) -> None:
    for on in (True, False):
        assert with_thinking({**ASK, **own}, on) == {**ASK, **own}


@pytest.mark.parametrize("field", ["enable_thinking", "reasoning_effort", "reasoning", "thinking",
                                   "thinking_budget", "thinking_token_budget"])
def test_an_empty_field_says_nothing(field: str) -> None:
    sent = with_thinking({**ASK, field: None}, False)
    assert sent["chat_template_kwargs"] == {"enable_thinking": False} and sent["thinking_budget"] == 0
    assert with_thinking({**ASK, field: None}, True)["chat_template_kwargs"] == {"enable_thinking": True}


def test_empty_template_settings_say_nothing() -> None:
    assert with_thinking({**ASK, "chat_template_kwargs": None}, False)["chat_template_kwargs"] == {
        "enable_thinking": False}
    assert with_thinking({**ASK, "chat_template_kwargs": {"enable_thinking": None}}, False)[
        "chat_template_kwargs"] == {"enable_thinking": False}


def test_engines_that_do_not_think_unasked_start_off() -> None:
    store = ThinkingStore(None)
    assert not any(store.is_on("m1", engine) for engine in ("mlx-serve", "mlx-dspark"))
    others = ("splash", "llama.cpp", "omlx", "mlx-dflash2", "mtplx", "vmlx", "")
    assert all(store.is_on("m1", engine) for engine in others)
    store.switch("m1", True)
    assert store.is_on("m1", "mlx-serve") and not store.is_on("m2", "mlx-serve")


def test_a_choice_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "data" / "thinking.json"
    store = ThinkingStore(path)
    assert store.is_on("m1", "splash") and not path.exists()
    store.switch("m1", False)
    store.switch("m2", False)
    store.switch("m2", True)
    again = ThinkingStore(path)
    assert [again.is_on(name, "splash") for name in ("m1", "m2", "m3")] == [False, True, True]
    assert [again.is_on(name, "mlx-serve") for name in ("m1", "m2", "m3")] == [False, True, False]


def test_without_a_file_the_choice_still_works() -> None:
    store = ThinkingStore(None)
    store.switch("m1", False)
    assert not store.is_on("m1", "splash") and store.is_on("m2", "splash")


@pytest.mark.parametrize("text", ["not json", "[]", '{"m1": "off"}', '{"m1": 0}', '{"m2": true, "m1": null}'])
def test_a_file_that_cannot_be_read_is_left_alone(tmp_path: Path, text: str) -> None:
    path = tmp_path / "thinking.json"
    path.write_text(text)
    store = ThinkingStore(path)
    assert store.is_on("m1", "splash") and not store.is_on("m2", "mlx-serve")
    store.switch("m1", False)
    assert not store.is_on("m1", "splash") and path.read_text() == text


def test_the_file_holds_only_what_was_chosen(tmp_path: Path) -> None:
    path = tmp_path / "thinking.json"
    store = ThinkingStore(path)
    store.is_on("never pressed", "splash")
    for name in ("b", "a"):
        store.switch(name, False)
    store.switch("b", True)
    assert json.loads(path.read_text()) == {"a": False, "b": True}
    assert [p.name for p in tmp_path.iterdir()] == ["thinking.json"]
