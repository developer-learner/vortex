"""The manager announces a model that became ready (AC-80, AC-85)."""

from __future__ import annotations

import time

from vortex.catalog import Catalog, CatalogEntry
from vortex.manager import Manager
from vortex.operations import OperationStore


class _Sidecars:
    def identifies(self, public_id: str, pid: int) -> bool:
        return False


class _Lifecycle:
    """Only what Manager.load touches: a free port and a spawn result."""

    def __init__(self, ready: bool = True) -> None:
        self.ready = ready
        self.sidecars = _Sidecars()

    def occupying_pid(self, entry: CatalogEntry) -> None:
        return None

    def owner_status(self, entry: CatalogEntry, pid: object) -> str:
        return "unloaded"

    def spawn(self, entry: CatalogEntry) -> tuple[None, bool]:
        return None, self.ready


def _load(ready: bool, **kwargs) -> str:
    entry = CatalogEntry(
        public_id="m", runtime="r", engine="e", launch_command=["serve"], port=8250,
        ready_url="http://127.0.0.1:8250/v1/models",
        chat_endpoint="http://127.0.0.1:8250/v1/chat/completions")
    ops = OperationStore()
    manager = Manager(Catalog(entries=[entry]), _Lifecycle(ready), ops, **kwargs)  # type: ignore[arg-type]
    op_id = manager.load("m")["operation"]
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        snap = ops.snapshot(op_id)
        assert snap is not None
        if snap["state"] in ("ready", "error"):
            return snap["state"]
        time.sleep(0.01)
    raise AssertionError("load never finished")


def test_on_ready_receives_the_entry_that_became_ready() -> None:
    seen: list[str] = []
    assert _load(True, on_ready=lambda entry: seen.append(entry.public_id)) == "ready"
    assert seen == ["m"]


def test_a_failed_load_is_not_announced() -> None:
    seen: list[str] = []
    assert _load(False, on_ready=lambda entry: seen.append(entry.public_id)) == "error"
    assert seen == []


def test_an_on_ready_that_breaks_never_fails_the_load() -> None:
    def broken(entry: CatalogEntry) -> None:
        raise RuntimeError("boom")

    assert _load(True, on_ready=broken) == "ready"


def test_on_ready_is_optional() -> None:
    assert _load(True) == "ready"
