"""Frozen suite v45: the speed measurement and the results store (AC-39, AC-40, AC-138, AC-139).

Observes only the locked surface `vortex.speedtest` (measure, SpeedTestError,
load_results, save_result, MAX_TOKENS, CONCURRENCY, TASKS). Measurements run against
the in-process fake OpenAI server, so request bodies are observable; the
missing-token-count case uses respx to shape the reply.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import httpx
import pytest
import respx

from tests.fake_server import FakeChatServer
from vortex.speedtest import (
    CONCURRENCY,
    MAX_TOKENS,
    TASKS,
    SpeedTestError,
    load_results,
    measure,
    save_result,
)


def _endpoint(server: FakeChatServer) -> str:
    return f"http://127.0.0.1:{server.port}/v1/chat/completions"


def test_measure_returns_the_three_speeds_from_real_replies() -> None:
    """measure() returns positive single_tps and multi_tps and a non-negative
    first_token_s from a serving model's replies (AC-138)."""
    server = FakeChatServer()
    try:
        result = measure(_endpoint(server), "fake-model")
    finally:
        server.stop()
    assert set(result) == {"single_tps", "multi_tps", "first_token_s"}
    for key in ("single_tps", "multi_tps", "first_token_s"):
        assert isinstance(result[key], (int, float)), key
    assert result["single_tps"] > 0 and result["multi_tps"] > 0
    # a local fake answers in about a millisecond: the rounded first-token
    # time may legitimately be 0.0, so only its sign is pinned
    assert result["first_token_s"] >= 0


def test_measure_asks_everyday_tasks_one_by_one_then_together() -> None:
    """One 1-token request for the first word, the four everyday tasks one after
    another, then the same four at once; no streaming, temperature 0 (AC-138)."""
    assert MAX_TOKENS == 256 and CONCURRENCY == 4
    assert len(TASKS) == 4 and len(set(TASKS)) == 4
    server = FakeChatServer()
    try:
        measure(_endpoint(server), "upstream-alias-x")
        bodies = list(server.requests)
    finally:
        server.stop()
    assert [b["max_tokens"] for b in bodies] == [1] + [MAX_TOKENS] * 8
    for body in bodies:
        assert body["model"] == "upstream-alias-x"
        assert body["temperature"] == 0
        assert body.get("stream", False) is False
        assert [m["role"] for m in body["messages"]] == ["user"]
    asked = [b["messages"][0]["content"] for b in bodies]
    assert asked[0] == TASKS[0], "the first word is timed on the first task"
    assert asked[1:5] == list(TASKS), "one at a time: every task once, in order"
    assert sorted(asked[5:]) == sorted(TASKS), "four at once: every task once"


def test_the_tasks_are_everyday_work_not_counting() -> None:
    """Counting is easy to guess ahead, which flatters some engines (AC-138)."""
    words = " ".join(TASKS).lower()
    assert "count from" not in words and "one to twenty" not in words
    assert "story" in words and "python" in words and "email" in words and "business" in words


@respx.mock
def test_one_at_a_time_is_all_tokens_over_all_time() -> None:
    """A slow task weighs by the time it took: the speed is the total tokens over
    the total time, not the average of four speeds (AC-138)."""
    url = "http://127.0.0.1:65530/v1/chat/completions"
    waits = {task: 0.18 if n == 3 else 0.02 for n, task in enumerate(TASKS)}

    def reply(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        time.sleep(waits[body["messages"][0]["content"]])
        return httpx.Response(200, json={"usage": {"completion_tokens": 40}})

    respx.post(url).mock(side_effect=reply)
    single = measure(url, "fake-model")["single_tps"]
    assert 300 < single <= 667, "160 tokens in 0.24 s; the average of four speeds would be 1556"


def test_measure_fails_when_the_model_answers_an_error() -> None:
    """A non-200 reply raises SpeedTestError (AC-39)."""
    server = FakeChatServer(anneal_failures=-1)
    try:
        with pytest.raises(SpeedTestError):
            measure(_endpoint(server), "fake-model")
    finally:
        server.stop()


def test_measure_fails_when_nothing_is_listening() -> None:
    """A connection failure raises SpeedTestError, not a raw httpx error (AC-39)."""
    server = FakeChatServer()
    endpoint = _endpoint(server)
    server.stop()
    with pytest.raises(SpeedTestError):
        measure(endpoint, "fake-model")


@respx.mock
def test_measure_fails_when_the_reply_has_no_token_count() -> None:
    """A 200 reply without usage.completion_tokens raises SpeedTestError whose
    message says so (AC-39)."""
    url = "http://127.0.0.1:65530/v1/chat/completions"
    respx.post(url).mock(return_value=httpx.Response(200, json={
        "choices": [{"index": 0, "message": {"role": "assistant", "content": "hi"}}],
    }))
    with pytest.raises(SpeedTestError) as info:
        measure(url, "fake-model")
    assert "token" in str(info.value).lower()


def test_save_result_stamps_and_keeps_the_latest_per_model(tmp_path: Path) -> None:
    """save_result stores the result plus tested_at under the model id, replaces
    only that model's previous result, and load_results reads it back (AC-40)."""
    path = tmp_path / "nested" / "speed-results.json"
    first = {"single_tps": 10.0, "multi_tps": 30.0, "first_token_s": 0.5}
    save_result(path, "a", first)
    save_result(path, "b", {"single_tps": 20.0, "multi_tps": 40.0, "first_token_s": 0.4})
    record = save_result(path, "a", {"single_tps": 11.0, "multi_tps": 31.0, "first_token_s": 0.6})
    assert record["single_tps"] == 11.0
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", record["tested_at"])
    results = load_results(path)
    assert set(results) == {"a", "b"}
    assert results["a"]["single_tps"] == 11.0, "the latest result replaces the old one"
    assert results["b"]["single_tps"] == 20.0, "other models are kept"
    assert "tested_at" in results["b"]


def test_a_saved_result_says_which_tasks_it_was_measured_with(tmp_path: Path) -> None:
    """Every new result carries `tasks` "everyday"; one saved before has no such
    field and stays readable (AC-139)."""
    path = tmp_path / "speed-results.json"
    path.write_text(json.dumps({"old": {"single_tps": 9.0, "tested_at": "2026-10-11 20:12"}}), encoding="utf-8")
    record = save_result(path, "new", {"single_tps": 10.0, "multi_tps": 30.0, "first_token_s": 0.5})
    assert record["tasks"] == "everyday"
    results = load_results(path)
    assert results["new"]["tasks"] == "everyday" and "tasks" not in results["old"]


def test_load_results_is_empty_for_a_missing_or_unreadable_file(tmp_path: Path) -> None:
    """No file, invalid JSON, or a non-object all read as no results (AC-40)."""
    assert load_results(tmp_path / "absent.json") == {}
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert load_results(bad) == {}
    listy = tmp_path / "list.json"
    listy.write_text("[1, 2]", encoding="utf-8")
    assert load_results(listy) == {}
