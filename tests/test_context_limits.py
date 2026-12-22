"""Remembering a limit per running process, and choosing what to show (AC-80..AC-86)."""

from __future__ import annotations

import threading
import time

from vortex import context_limits
from vortex.catalog import CatalogEntry
from vortex.lifecycle import SCAN_UNKNOWN


def _entry(ctx_size: int | None = None, public_id: str = "m") -> CatalogEntry:
    return CatalogEntry(
        public_id=public_id, runtime="r", engine="e", launch_command=["serve", public_id], port=8250,
        ready_url="http://127.0.0.1:8250/v1/models",
        chat_endpoint="http://127.0.0.1:8250/v1/chat/completions", ctx_size=ctx_size)


def _limits(read=lambda entry: None, estimate=lambda entry: None, attempts: int = 3) -> context_limits.ContextLimits:
    return context_limits.ContextLimits(read=read, estimate=estimate, attempts=attempts, retry_wait=0.01)


def test_the_order_is_reported_then_catalog_then_estimate_then_unknown() -> None:
    limits = _limits(read=lambda entry: 1000, estimate=lambda entry: 3000)
    assert limits.view(_entry(2000), None) == (2000, "catalog")
    assert limits.view(_entry(), None) == (3000, "estimated")
    assert _limits().view(_entry(), None) == (None, "unknown")
    limits.remember(_entry(2000), lambda entry: 7)
    assert limits.view(_entry(2000), 7) == (1000, "reported")


def test_a_reported_limit_belongs_to_one_process() -> None:
    limits = _limits(read=lambda entry: 1000)
    limits.remember(_entry(), lambda entry: 7)
    assert limits.view(_entry(), None) == (None, "unknown"), "stopped"
    assert limits.view(_entry(), 8) == (None, "unknown"), "another process holds the port"
    assert limits.view(_entry(public_id="other"), 7) == (None, "unknown"), "another model"


def test_an_incomplete_scan_keeps_the_last_known_limit() -> None:
    limits = _limits(read=lambda entry: 1000)
    limits.remember(_entry(), lambda entry: 7)
    assert limits.view(_entry(), SCAN_UNKNOWN) == (1000, "reported")


def test_a_relaunch_replaces_the_limit() -> None:
    answers = iter([1000, 2000])
    limits = _limits(read=lambda entry: next(answers))
    limits.remember(_entry(), lambda entry: 7)
    limits.remember(_entry(), lambda entry: 8)
    assert limits.view(_entry(), 8) == (2000, "reported")
    assert limits.view(_entry(), 7) == (None, "unknown")


def test_an_answer_is_dropped_when_the_process_changed_meanwhile() -> None:
    pids = iter([7, 8, 8, 8, 8, 8])
    limits = _limits(read=lambda entry: 1000, attempts=1)
    limits.remember(_entry(), lambda entry: next(pids))
    assert limits.view(_entry(), 7) == (None, "unknown")
    assert limits.view(_entry(), 8) == (None, "unknown")


def test_a_failed_read_is_tried_again_a_few_times_only() -> None:
    answers = iter([None, None, 1000])
    limits = _limits(read=lambda entry: next(answers))
    limits.remember(_entry(), lambda entry: 7)
    assert limits.view(_entry(), 7) == (1000, "reported")

    calls: list[str] = []
    silent = _limits(read=lambda entry: calls.append(entry.public_id))
    silent.remember(_entry(), lambda entry: 7)
    assert len(calls) == 3
    assert silent.view(_entry(4096), 7) == (4096, "catalog")


def test_nothing_is_read_when_nothing_is_running() -> None:
    calls: list[str] = []
    _limits(read=lambda entry: calls.append(entry.public_id)).remember(_entry(), lambda entry: None)
    assert calls == []


def test_a_reader_or_estimator_that_breaks_is_contained() -> None:
    def broken(entry: CatalogEntry) -> int:
        raise RuntimeError("boom")

    limits = _limits(read=broken, estimate=broken)
    limits.remember(_entry(), lambda entry: 7)
    assert limits.view(_entry(), 7) == (None, "unknown")


def test_start_does_not_wait_for_the_server() -> None:
    release = threading.Event()

    def slow(entry: CatalogEntry) -> int:
        release.wait(10)
        return 1000

    limits = _limits(read=slow)
    began = time.monotonic()
    limits.start(_entry(), lambda entry: 7)
    assert time.monotonic() - began < 1
    assert limits.view(_entry(), 7) == (None, "unknown")
    release.set()
    deadline = time.monotonic() + 5
    while limits.view(_entry(), 7)[0] is None and time.monotonic() < deadline:
        time.sleep(0.01)
    assert limits.view(_entry(), 7) == (1000, "reported")


def test_an_estimate_is_worked_out_once() -> None:
    calls: list[str] = []

    def estimate(entry: CatalogEntry) -> int | None:
        calls.append(entry.public_id)
        return None if entry.public_id == "none" else 3000

    limits = _limits(estimate=estimate)
    for _ in range(5):
        limits.view(_entry(), None)
        limits.view(_entry(public_id="none"), None)
    assert sorted(calls) == ["m", "none"]


def test_a_readded_model_with_another_command_gets_its_own_estimate() -> None:
    limits = _limits(estimate=lambda entry: len(entry.launch_command) * 1000)
    changed = _entry().model_copy(update={"launch_command": ["serve", "m", "more"]})
    assert limits.view(_entry(), None) == (2000, "estimated")
    assert limits.view(changed, None) == (3000, "estimated")
