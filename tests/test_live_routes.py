"""GET and POST /api/live-speed (AC-129)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from vortex.live_routes import register_live_routes
from vortex.live_speed import LiveSpeed
from vortex.speed_averages import SpeedAverages

from vortex.catalog import Catalog, CatalogEntry


def _entry(public_id: str, port: int) -> CatalogEntry:
    return CatalogEntry(public_id=public_id, runtime="omlx", engine="omlx", launch_command=["x"], port=port,
                        ready_url="http://127.0.0.1:1/v1/models", ram_estimate_gb=20,
                        chat_endpoint="http://127.0.0.1:1/v1/chat/completions")


def test_models_that_are_loaded_busy_or_measured_are_listed() -> None:
    live, looked, app = LiveSpeed(SpeedAverages()), [], FastAPI()
    catalog = Catalog(entries=[_entry(n, i) for i, n in enumerate(("loaded", "busy", "measured", "unused"), 1)])

    def find_loaded() -> set[str]:
        looked.append(1)
        return {"loaded"}

    register_live_routes(app, catalog, live, find_loaded)
    client = TestClient(app)
    meter = live.begin("busy")
    live.averages.add("measured", "alone", [100, 1, 1, 0])
    rows = client.get("/api/live-speed").json()["models"]
    assert [(r["public_id"], r["loaded"], r["jobs"]) for r in rows] == [
        ("loaded", True, 0), ("busy", False, 1), ("measured", False, 0)]
    assert rows[2] == {
        "public_id": "measured", "display_name": rows[2]["display_name"], "quant": rows[2]["quant"],
        "runtime": "omlx", "ram_gb": 20.0, "loaded": False, "jobs": 0, "now": None, "sharing": None,
        "first_word_s": None, **{k: {"tps": 100.0, "answers": 1, "about": False} for k in ("today", "week", "all_time")}}
    meter.end()
    assert len(client.get("/api/live-speed").json()["models"]) == 2
    assert len(looked) == 1, "what is loaded is not looked up every second"
    assert client.post("/api/live-speed", json={"on": False}).json() == {"on": False}
    assert client.get("/api/live-speed").json() == {"on": False, "models": []} and len(looked) == 1
