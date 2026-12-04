"""Frozen suite v49: the dashboard adds a discovered MTPLX pack (AC-57).

Observes the locked surface only: the add route, with an injected discovery
that reports one MTPLX pack. The default-discovery pin (AC-55) lives in
test_discovered_models_api.py::test_build_app_defaults_to_real_model_discovery.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog
from vortex.discovery import DiscoveredModel

PACK = "/Users/me/.mtplx/models/Youssofal--Inkling-2-Mini-MTPLX-Optimized-Quality"
KEY = "youssofal--inkling-2-mini-mtplx-optimized-quality"


def test_adding_a_discovered_pack_creates_a_persisted_mtplx_entry(tmp_path: Path) -> None:
    pack = DiscoveredModel(
        key=KEY, display_name="Inkling-2-Mini-MTPLX-Optimized-Quality",
        publisher="Youssofal", architecture="inkling2_loop", size_bytes=20 * 2**30,
        fmt="mtplx", source="mtplx", path=PACK)
    local = tmp_path / "catalog.local.json"
    app = build_app(catalog=Catalog(entries=[]), sidecar_dir=tmp_path / "sidecars",
                    model_discovery=lambda catalog_entries=None: [pack],
                    local_catalog_path=local)
    with TestClient(app) as client:
        resp = client.post(f"/api/discovered-models/{KEY}/add")
    assert resp.status_code == 201
    added = resp.json()["added"]
    assert added["runtime"] == "mtplx"
    assert added["launch_command"][1:4] == [
        "quickstart", "--model", "Youssofal/Inkling-2-Mini-MTPLX-Optimized-Quality"]
    saved = json.loads(local.read_text())["entries"]
    assert [e["public_id"] for e in saved] == [KEY]
