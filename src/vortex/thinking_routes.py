"""FastAPI routes for toggling per-model thinking mode."""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StrictBool

from .catalog import Catalog
from .thinking import ThinkingStore

logger = logging.getLogger(__name__)


class ThinkingRequest(BaseModel):
    """Request body for the thinking toggle endpoint."""

    on: StrictBool


def register_thinking_routes(
    app: FastAPI, catalog: Catalog, thinking: ThinkingStore
) -> None:
    """Register the POST /api/models/{public_id}/thinking route."""

    @app.post("/api/models/{public_id}/thinking")
    async def toggle_thinking(public_id: str, body: ThinkingRequest) -> dict:
        entry = catalog.by_public_id(public_id)
        if entry is None:
            raise HTTPException(status_code=404, detail="unknown")

        thinking.switch(public_id, body.on)
        state = thinking.is_on(public_id, entry.engine)

        logger.info(
            "Thinking toggled for %s: %s", public_id, state
        )

        return {"public_id": public_id, "thinking": state}