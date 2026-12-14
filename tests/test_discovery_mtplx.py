"""Frozen suite v49: MTPLX packs in model discovery (AC-55, AC-56).

`discover_models` takes an optional `mtplx` callable returning pack rows (the
shape `mtplx_rows` produces); the LM Studio fetch and path map are injected,
so nothing on the host is read.
"""

from __future__ import annotations

from vortex.catalog import CatalogEntry
from vortex.discovery import discover_models

PACK = "/Users/me/.mtplx/models/Youssofal--Qwen3.8-27B-MTPLX-Optimized-Quality"
ROW = {
    "key": "youssofal--qwen3.8-27b-mtplx-optimized-quality",
    "display_name": "Qwen3.8-27B-MTPLX-Optimized-Quality",
    "publisher": "Youssofal",
    "architecture": "qwen3_5",
    "size_bytes": 30_000_000_000,
    "path": PACK,
    "repo_id": "Youssofal/Qwen3.8-27B-MTPLX-Optimized-Quality",
}
LMS_ROW = {"key": "alpha-mlx", "display_name": "Alpha", "format": "mlx",
           "architecture": "qwen3", "path": "/models/pub/Alpha"}


def _entry(**overrides: object) -> CatalogEntry:
    base: dict[str, object] = {
        "public_id": "hand", "runtime": "mtplx", "engine": "mtplx",
        "launch_command": ["/bin/true"], "port": 8001,
        "ready_url": "http://127.0.0.1:8001/v1/models",
        "chat_endpoint": "http://127.0.0.1:8001/v1/chat/completions",
    }
    base.update(overrides)
    return CatalogEntry.model_validate(base)


def _discover(entries: list[CatalogEntry], lms: list[dict] | None = None) -> list:
    return discover_models(catalog_entries=entries, fetch=lambda _url: list(lms or []),
                           paths=dict, mtplx=lambda: [dict(ROW)])


def test_a_pack_row_becomes_an_mtplx_discovered_model() -> None:
    (model,) = _discover([])
    assert model.key == ROW["key"]
    assert model.display_name == ROW["display_name"]
    assert model.publisher == "Youssofal"
    assert model.architecture == "qwen3_5"
    assert model.size_bytes == 30_000_000_000
    assert model.fmt == "mtplx"
    assert model.source == "mtplx"
    assert model.path == PACK
    assert model.loaded is False
    assert model.in_catalog is False


def test_without_the_pack_scan_discovery_is_unchanged() -> None:
    assert discover_models(catalog_entries=[], fetch=lambda _url: [], paths=dict) == []


def test_lm_studio_rows_come_first_then_packs() -> None:
    models = _discover([], lms=[LMS_ROW])
    assert [(m.key, m.source) for m in models] == [
        ("alpha-mlx", "lmstudio"), (ROW["key"], "mtplx")]


def test_pack_is_in_catalog_when_an_entry_launches_its_repo_id() -> None:
    """The shipped config entry starts MTPLX by repo id, not by folder (AC-56)."""
    entry = _entry(launch_command=[
        "/opt/homebrew/bin/mtplx", "quickstart", "--model",
        "Youssofal/Qwen3.8-27B-MTPLX-Optimized-Quality", "--port", "8001"])
    (model,) = _discover([entry])
    assert model.in_catalog is True


def test_pack_is_in_catalog_when_an_entry_serves_its_folder() -> None:
    (model,) = _discover([_entry(source_path=PACK)])
    assert model.in_catalog is True


def test_pack_is_in_catalog_when_an_entry_is_named_by_its_key() -> None:
    (model,) = _discover([_entry(upstream_alias=ROW["key"])])
    assert model.in_catalog is True


def test_unrelated_entry_leaves_the_pack_new() -> None:
    entry = _entry(launch_command=[
        "/opt/homebrew/bin/mtplx", "quickstart", "--model",
        "Youssofal/Qwen3.8-27B-MTPLX-Optimized-Speed", "--port", "8001"])
    (model,) = _discover([entry])
    assert model.in_catalog is False
