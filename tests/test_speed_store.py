"""The file that keeps the measured speeds (AC-128)."""

from __future__ import annotations

from pathlib import Path

import pytest
from vortex.speed_store import SpeedStore


def test_what_is_saved_is_read_back(tmp_path: Path) -> None:
    path = tmp_path / "data" / "live.json"
    assert SpeedStore(path).load() == (True, {}), "measuring starts on"
    totals = {"m": {"alone": [10.0, 1.5, 1.0, 0.0], "2026-12-28": [10.0, 1.5, 1.0, 0.0]}}
    SpeedStore(path).save(False, totals)
    assert SpeedStore(path).load() == (False, totals)
    assert [p.name for p in path.parent.iterdir()] == ["live.json"]


@pytest.mark.parametrize("text", ["{", "[]", '{"on": true}', '{"on": true, "models": {"m": {"alone": [1]}}}'])
def test_a_file_that_cannot_be_read_is_left_alone(tmp_path: Path, text: str) -> None:
    path = tmp_path / "live.json"
    path.write_text(text)
    store = SpeedStore(path)
    assert store.load() == (True, {})
    store.save(True, {"m": {"alone": [1.0, 1.0, 1.0, 0.0]}})
    assert path.read_text() == text


def test_a_place_that_cannot_be_written_stops_nothing(tmp_path: Path) -> None:
    (tmp_path / "file").write_text("")
    SpeedStore(tmp_path / "file" / "live.json").save(True, {})
    SpeedStore(None).save(True, {})
    assert SpeedStore(None).load() == (True, {})
