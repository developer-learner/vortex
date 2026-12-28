"""Live speed for the Speed page: the switch, the speeds now and the averages."""

from __future__ import annotations

import time
from collections.abc import Callable

from fastapi import FastAPI
from pydantic import BaseModel, StrictBool

from .catalog import Catalog
from .live_speed import LiveSpeed

LOADED_FOR_SECONDS = 5.0  # finding out what is loaded is slow, and the page asks every second


class Switch(BaseModel):
    on: StrictBool


def register_live_routes(
    app: FastAPI, catalog: Catalog, live: LiveSpeed, find_loaded: Callable[[], set[str]]
) -> None:
    known: dict[str, tuple[float, set[str]]] = {}

    def loaded() -> set[str]:
        at, found = known.get("loaded", (0.0, set()))
        if not at or time.monotonic() - at > LOADED_FOR_SECONDS:
            found = find_loaded()
            known["loaded"] = (time.monotonic(), found)
        return found

    @app.get("/api/live-speed")
    def live_view() -> dict:
        if not live.averages.on:
            return {"on": False, "models": []}
        ready, models = loaded(), []
        for entry in catalog.entries:
            jobs, now = live.now(entry.public_id)
            speeds = live.averages.view(entry.public_id)
            is_loaded = entry.public_id in ready
            if not (is_loaded or jobs or any(v is not None for v in speeds.values())):
                continue
            models.append({
                "public_id": entry.public_id,
                "display_name": entry.display_name,
                "quant": entry.quant,
                "runtime": entry.runtime,
                "ram_gb": entry.ram_estimate_gb,
                "loaded": is_loaded,
                "jobs": jobs,
                "now": now,
                **speeds,
            })
        return {"on": True, "models": models}

    @app.post("/api/live-speed")
    def live_switch(wanted: Switch) -> dict:
        live.switch(wanted.on)
        return {"on": live.averages.on}