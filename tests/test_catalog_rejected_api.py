"""Frozen suite v54: set-aside local catalog rows reach clients (AC-69, AC-70).

Observes the locked surface only: vortex.catalog:load_catalog builds the
catalog from real files, vortex.app:build_app serves it with an injected
discovery, and the declared /api/catalog and add routes are called.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import load_catalog
from vortex.discovery import DiscoveredModel

MODEL_PATH = "/models/pub/Alpha-MLX-4bit"


def _raw(public_id: str, port: int) -> dict:
    return {
        "public_id": public_id,
        "runtime": "mlx-serve",
        "engine": "mlx-serve",
        "launch_command": ["/bin/true"],
        "port": port,
        "ready_url": f"http://127.0.0.1:{port}/v1/models",
        "chat_endpoint": f"http://127.0.0.1:{port}/v1/chat/completions",
    }


def _alpha() -> DiscoveredModel:
    return DiscoveredModel(
        key="alpha-mlx", display_name="alpha-mlx", publisher="pub", architecture="qwen3",
        quantization="4bit", size_bytes=1_000_000_000, max_context=32768, fmt="mlx",
        source="lmstudio", path=MODEL_PATH)


def _client(tmp_path: Path, local_rows: list[dict]) -> tuple[TestClient, Path]:
    config = tmp_path / "catalog.json"
    config.write_text(json.dumps({"entries": [_raw("cfg", 8300)]}), encoding="utf-8")
    local = tmp_path / "catalog.local.json"
    local.write_text(json.dumps({"entries": local_rows}), encoding="utf-8")
    app = build_app(
        catalog=load_catalog(config, local_path=local),
        sidecar_dir=tmp_path / "sidecars",
        model_discovery=lambda catalog_entries=None: [_alpha()],
        local_catalog_path=local,
        on_shutdown=lambda: None,
        on_restart=lambda: None,
    )
    return TestClient(app), local


def test_catalog_lists_set_aside_rows_with_reasons(tmp_path: Path) -> None:
    """/api/catalog carries one {public_id, reason} per set-aside row (AC-70)."""
    client, _ = _client(tmp_path, [_raw("clash", 8300), _raw("ok", 8201)])
    body = client.get("/api/catalog").json()
    assert [e["public_id"] for e in body["entries"]] == ["cfg", "ok"]
    assert len(body["rejected"]) == 1
    row = body["rejected"][0]
    assert set(row) == {"public_id", "reason"}
    assert row["public_id"] == "clash"
    assert "duplicate port" in row["reason"]


def test_catalog_rejected_is_empty_when_every_row_loads(tmp_path: Path) -> None:
    client, _ = _client(tmp_path, [_raw("ok", 8201)])
    assert client.get("/api/catalog").json()["rejected"] == []


def test_healthy_local_entry_is_served_beside_a_set_aside_row(tmp_path: Path) -> None:
    """The healthy local entry is served even though another row was set aside (AC-66)."""
    client, _ = _client(tmp_path, [_raw("clash", 8300), _raw("ok", 8201)])
    rows = {e["public_id"]: e for e in client.get("/api/catalog").json()["entries"]}
    assert rows["ok"]["origin"] == "local"
    assert rows["cfg"]["port"] == 8300


def test_add_keeps_set_aside_rows_in_the_local_file(tmp_path: Path) -> None:
    """Adding a model rewrites the file without losing the set-aside row (AC-69)."""
    clash = _raw("clash", 8300)
    client, local = _client(tmp_path, [clash, _raw("ok", 8201)])
    assert client.post("/api/discovered-models/alpha-mlx/add").status_code == 201
    rows = json.loads(local.read_text(encoding="utf-8"))["entries"]
    assert [r["public_id"] for r in rows] == ["ok", "alpha-mlx", "clash"]
    assert rows[2] == clash
    assert [r["public_id"] for r in client.get("/api/catalog").json()["rejected"]] == ["clash"]
