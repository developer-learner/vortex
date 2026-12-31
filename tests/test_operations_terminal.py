"""Frozen suite v101: terminal OperationStore states are immutable (AC-145)."""

from __future__ import annotations

from vortex.operations import OperationStore


def test_operation_store_terminal_state_is_immutable() -> None:
    """Once an operation reaches a terminal state, late worker updates cannot overwrite it (AC-145)."""
    store = OperationStore()
    op_err = store.create("load", "m1")
    assert store.update(op_err, state="error", phase="failed", message="aborted by forced restart") is True
    assert store.update(op_err, state="error", phase="failed", message="exited early rc=-9") is False
    assert store.update(op_err, state="ready", phase="done", message="") is False
    snap = store.snapshot(op_err)
    assert snap is not None
    assert snap["state"] == "error"
    assert snap["phase"] == "failed"
    assert snap["message"] == "aborted by forced restart"

    op_un = store.create("unload", "m2")
    assert store.update(op_un, state="error", phase="failed", message="aborted by forced restart") is True
    assert store.update(op_un, state="unloaded", phase="done", message="") is False
    snap_un = store.snapshot(op_un)
    assert snap_un is not None
    assert snap_un["state"] == "error"
    assert snap_un["message"] == "aborted by forced restart"
