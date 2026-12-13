"""Frozen suite v39/v54: entry origin, the local catalog file, add/remove/save
(AC-31, AC-34, AC-35 — the catalog-level half; the routes are in
tests/test_catalog_add_api.py). v54: a bad local row is set aside instead of
stopping startup (AC-66..AC-69)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vortex.catalog import Catalog, CatalogEntry, load_catalog, save_local_entries


def _raw(public_id: str, port: int, **overrides: object) -> dict:
    base: dict[str, object] = {
        "public_id": public_id,
        "runtime": "mlx-serve",
        "engine": "mlx-serve",
        "launch_command": ["/bin/true"],
        "port": port,
        "ready_url": f"http://127.0.0.1:{port}/v1/models",
        "chat_endpoint": f"http://127.0.0.1:{port}/v1/chat/completions",
    }
    base.update(overrides)
    return base


def _write(path: Path, entries: list[dict]) -> Path:
    path.write_text(json.dumps({"entries": entries}), encoding="utf-8")
    return path


def test_entries_default_to_config_origin_and_no_source_path() -> None:
    entry = CatalogEntry.model_validate(_raw("m1", 8300))
    assert entry.origin == "config"
    assert entry.source_path is None


def test_load_merges_the_local_file_as_local_origin(tmp_path: Path) -> None:
    """Local-file entries join the catalog with origin 'local' (AC-35)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = _write(tmp_path / "catalog.local.json",
                   [_raw("added", 8200, source_path="/models/x")])
    catalog = load_catalog(config, local_path=local)
    assert catalog.by_public_id("cfg").origin == "config"
    added = catalog.by_public_id("added")
    assert added is not None and added.origin == "local"
    assert added.source_path == "/models/x"


def test_load_without_a_local_file_is_just_the_config(tmp_path: Path) -> None:
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    catalog = load_catalog(config, local_path=tmp_path / "missing.json")
    assert [e.public_id for e in catalog.entries] == ["cfg"]


def test_local_rows_colliding_with_config_are_set_aside(tmp_path: Path) -> None:
    """Config wins a collision; the local row is set aside with its reason (AC-66)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = _write(tmp_path / "catalog.local.json", [
        _raw("other", 8300),
        _raw("cfg", 8201),
        _raw("ok", 8202),
    ])
    catalog = load_catalog(config, local_path=local)
    assert [e.public_id for e in catalog.entries] == ["cfg", "ok"]
    assert catalog.by_public_id("cfg").origin == "config"
    assert catalog.by_public_id("cfg").port == 8300
    assert catalog.by_public_id("ok").origin == "local"
    assert [r.public_id for r in catalog.rejected] == ["other", "cfg"]
    assert "duplicate port" in catalog.rejected[0].reason
    assert "8300" in catalog.rejected[0].reason
    assert "duplicate public id" in catalog.rejected[1].reason


def test_earlier_local_row_wins_a_local_collision(tmp_path: Path) -> None:
    """Among local rows, file order decides (AC-66)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = _write(tmp_path / "catalog.local.json", [
        _raw("first", 8200),
        _raw("second", 8200),
        _raw("first", 8205),
    ])
    catalog = load_catalog(config, local_path=local)
    assert [e.public_id for e in catalog.entries] == ["cfg", "first"]
    assert catalog.by_public_id("first").port == 8200
    assert [r.public_id for r in catalog.rejected] == ["second", "first"]
    assert "duplicate port" in catalog.rejected[0].reason
    assert "duplicate public id" in catalog.rejected[1].reason


def test_invalid_local_rows_are_set_aside(tmp_path: Path) -> None:
    """A row that is not a valid entry is set aside as 'invalid entry' (AC-67)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = _write(tmp_path / "catalog.local.json", [
        {"public_id": "half"},
        "not a row",
        _raw("bad url", 8203),
        _raw("good", 8204),
    ])
    catalog = load_catalog(config, local_path=local)
    assert [e.public_id for e in catalog.entries] == ["cfg", "good"]
    assert [r.public_id for r in catalog.rejected] == ["half", None, "bad url"]
    for rejected in catalog.rejected:
        assert rejected.reason.startswith("invalid entry")


def test_a_clean_local_file_sets_nothing_aside(tmp_path: Path) -> None:
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = _write(tmp_path / "catalog.local.json", [_raw("added", 8200)])
    assert load_catalog(config, local_path=local).rejected == []
    assert load_catalog(config).rejected == []


def test_unreadable_local_file_is_moved_aside(tmp_path: Path) -> None:
    """Broken JSON: start with config only and keep the text on disk (AC-68)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = tmp_path / "catalog.local.json"
    local.write_text("{broken", encoding="utf-8")
    catalog = load_catalog(config, local_path=local)
    assert [e.public_id for e in catalog.entries] == ["cfg"]
    assert len(catalog.rejected) == 1
    assert catalog.rejected[0].public_id is None
    assert "unreadable" in catalog.rejected[0].reason
    kept = tmp_path / "catalog.local.json.unreadable"
    assert kept.read_text(encoding="utf-8") == "{broken"
    assert not local.exists()


def test_local_file_without_an_entries_list_is_moved_aside(tmp_path: Path) -> None:
    """Valid JSON of the wrong shape is unreadable too (AC-68)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = tmp_path / "catalog.local.json"
    local.write_text(json.dumps([_raw("added", 8200)]), encoding="utf-8")
    catalog = load_catalog(config, local_path=local)
    assert [e.public_id for e in catalog.entries] == ["cfg"]
    assert "unreadable" in catalog.rejected[0].reason
    assert (tmp_path / "catalog.local.json.unreadable").exists()
    assert not local.exists()


def test_save_writes_set_aside_rows_back_unchanged(tmp_path: Path) -> None:
    """Saving after an add keeps every set-aside row, after the local entries (AC-69)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    clash = _raw("clash", 8300)
    half = {"public_id": "half", "note": "kept as written"}
    local = _write(tmp_path / "catalog.local.json", [clash, _raw("ok", 8201), half])
    catalog = load_catalog(config, local_path=local)
    catalog.add(CatalogEntry.model_validate(_raw("new", 8202, origin="local")))
    save_local_entries(catalog, local)
    rows = json.loads(local.read_text(encoding="utf-8"))["entries"]
    assert [r.get("public_id") for r in rows] == ["ok", "new", "clash", "half"]
    assert rows[2] == clash
    assert rows[3] == half
    reloaded = load_catalog(config, local_path=local)
    assert [e.public_id for e in reloaded.entries] == ["cfg", "ok", "new"]
    assert [r.public_id for r in reloaded.rejected] == ["clash", "half"]


def test_save_after_an_unreadable_file_keeps_the_moved_copy(tmp_path: Path) -> None:
    """The moved-aside text survives later saves (AC-68, AC-69)."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    local = tmp_path / "catalog.local.json"
    local.write_text("{broken", encoding="utf-8")
    catalog = load_catalog(config, local_path=local)
    catalog.add(CatalogEntry.model_validate(_raw("new", 8202, origin="local")))
    save_local_entries(catalog, local)
    rows = json.loads(local.read_text(encoding="utf-8"))["entries"]
    assert [r["public_id"] for r in rows] == ["new"]
    kept = tmp_path / "catalog.local.json.unreadable"
    assert kept.read_text(encoding="utf-8") == "{broken"


def test_add_appends_and_rejects_duplicates() -> None:
    catalog = Catalog(entries=[CatalogEntry.model_validate(_raw("cfg", 8300))])
    catalog.add(CatalogEntry.model_validate(_raw("new", 8200, origin="local")))
    assert catalog.by_public_id("new") is not None
    with pytest.raises(ValueError, match="duplicate public id"):
        catalog.add(CatalogEntry.model_validate(_raw("new", 8201, origin="local")))
    with pytest.raises(ValueError, match="duplicate port"):
        catalog.add(CatalogEntry.model_validate(_raw("newer", 8300, origin="local")))
    assert [e.public_id for e in catalog.entries] == ["cfg", "new"]


def test_remove_only_removes_local_entries() -> None:
    """Config entries cannot be removed; unknown ids raise KeyError (AC-34)."""
    catalog = Catalog(entries=[
        CatalogEntry.model_validate(_raw("cfg", 8300)),
        CatalogEntry.model_validate(_raw("added", 8200, origin="local")),
    ])
    with pytest.raises(ValueError, match="config"):
        catalog.remove("cfg")
    with pytest.raises(KeyError):
        catalog.remove("nope")
    removed = catalog.remove("added")
    assert removed.public_id == "added"
    assert [e.public_id for e in catalog.entries] == ["cfg"]


def test_save_writes_only_local_entries_and_round_trips(tmp_path: Path) -> None:
    """The local file holds exactly the local entries and reloads identically."""
    config = _write(tmp_path / "catalog.json", [_raw("cfg", 8300)])
    catalog = load_catalog(config)
    catalog.add(CatalogEntry.model_validate(
        _raw("added", 8200, origin="local", source_path="/models/x")))
    local = tmp_path / "catalog.local.json"
    save_local_entries(catalog, local)
    saved = json.loads(local.read_text(encoding="utf-8"))
    assert [e["public_id"] for e in saved["entries"]] == ["added"]
    reloaded = load_catalog(config, local_path=local)
    assert reloaded.by_public_id("added").source_path == "/models/x"
    assert reloaded.by_public_id("added").origin == "local"
    assert json.loads(config.read_text(encoding="utf-8"))["entries"][0]["public_id"] == "cfg"
