"""Thinking-mode request shaping and per-model choice persistence."""

from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path
from typing import Final

logger = logging.getLogger(__name__)

_THINKING_FIELDS: Final[frozenset[str]] = frozenset(
    {
        "enable_thinking",
        "reasoning_effort",
        "reasoning",
        "thinking",
        "thinking_budget",
        "thinking_token_budget",
    }
)


def _has_active_thinking_field(obj: dict[str, object]) -> bool:
    """Return True when any thinking-related key is present and not None."""
    return any(field in obj and obj[field] is not None for field in _THINKING_FIELDS)


def with_thinking(body: dict[str, object], on: bool) -> dict[str, object]:
    """Return a request body copy configured for the given thinking mode.

    Never mutates *body* or anything reachable from it.  When the request
    already declares a thinking preference (at the top level or inside
    ``chat_template_kwargs``), the content is returned unchanged.
    """
    if _has_active_thinking_field(body):
        return body

    raw_ctk: object = body.get("chat_template_kwargs")

    # chat_template_kwargs that is neither an object nor None → bail out.
    if raw_ctk is not None and not isinstance(raw_ctk, dict):
        return body

    ctk: dict[str, object]
    if isinstance(raw_ctk, dict):
        if _has_active_thinking_field(raw_ctk):
            return body
        ctk = dict(raw_ctk)
    else:
        ctk = {}

    ctk["enable_thinking"] = on

    result = dict(body)
    result["chat_template_kwargs"] = ctk

    if not on:
        result["thinking_budget"] = 0

    return result


class ThinkingStore:
    """Remembers the user's per-model thinking choice."""

    def __init__(self, path: Path | None) -> None:
        self._lock: threading.Lock = threading.Lock()
        self._choices: dict[str, bool] = {}
        self._path: Path | None = path

        if path is None or not path.exists():
            return

        try:
            text: str = path.read_text(encoding="utf-8")
            data: object = json.loads(text)
            if not isinstance(data, dict):
                raise TypeError(
                    f"Expected JSON object, got {type(data).__name__}"
                )
            validated: dict[str, bool] = {}
            for key, value in data.items():
                if not isinstance(value, bool):
                    raise TypeError(
                        f"Expected bool for model '{key}', "
                        f"got {type(value).__name__}"
                    )
                validated[key] = value
            self._choices = validated
        except (OSError, ValueError, TypeError) as exc:
            logger.exception("Failed to load thinking store from %s", path)
            self._choices = {}
            self._path = None

    def is_on(self, public_id: str, engine: str) -> bool:
        """Return the user's thinking choice for *public_id*.

        Falls back to ``False`` for engines that do not think unless asked
        (``mlx-serve``, ``mlx-dspark``) and ``True`` for everything else.
        """
        if public_id in self._choices:
            return self._choices[public_id]
        return engine not in ("mlx-serve", "mlx-dspark")

    def switch(self, public_id: str, on: bool) -> None:
        """Record the user's thinking choice and persist it."""
        with self._lock:
            self._choices[public_id] = on
            self._save()

    def _save(self) -> None:
        """Write choices to disk atomically.  Caller must hold the lock."""
        path = self._path
        if path is None:
            return

        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = path.with_suffix(".tmp")
            tmp_path.write_text(
                json.dumps(self._choices, sort_keys=True),
                encoding="utf-8",
            )
            os.replace(tmp_path, path)
        except OSError:
            logger.exception("Failed to save thinking store to %s", path)