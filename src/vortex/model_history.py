"""Persistent history of model usage timestamps."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path

logger = logging.getLogger(__name__)

SAVE_EVERY_SECONDS = 60.0


class ModelHistory:
    def __init__(
        self, path: Path | None = None, clock: Callable[[], float] = time.time
    ) -> None:
        self._path = path
        self._clock = clock
        self._rows: dict[str, dict[str, object]] = {}
        self._lock = threading.Lock()

        if path is None:
            return
        try:
            if not path.exists():
                return
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise TypeError("model history must be a JSON object")
            loaded: dict[str, dict[str, object]] = {}
            for key, value in data.items():
                if not isinstance(key, str) or not isinstance(value, dict):
                    raise TypeError("model history values must be objects")
                loaded[key] = value
            self._rows = loaded
        except (OSError, ValueError, TypeError):
            logger.exception("Could not read model history from %s", path)
            self._rows = {}
            self._path = None

    def note(self, public_ids: Iterable[str]) -> None:
        with self._lock:
            today = time.strftime("%Y-%m-%d", time.localtime(self._clock()))
            added = False
            for public_id in public_ids:
                if public_id not in self._rows:
                    self._rows[public_id] = {
                        "added_on": today,
                        "added_approx": False,
                        "last_used": None,
                    }
                    added = True
            if added:
                self._save()

    def used(self, public_id: str) -> None:
        with self._lock:
            row = self._rows.get(public_id, {})
            now = self._clock()
            last_used = row.get("last_used")
            if (
                isinstance(last_used, (int, float))
                and not isinstance(last_used, bool)
                and 0 <= now - last_used < SAVE_EVERY_SECONDS
            ):
                return
            row["last_used"] = now
            self._rows[public_id] = row
            self._save()

    def view(self, public_id: str) -> dict[str, object]:
        with self._lock:
            row = self._rows.get(public_id, {})
            return {
                "added_on": row.get("added_on"),
                "added_approx": bool(row.get("added_approx")),
                "last_used": row.get("last_used"),
            }

    def _save(self) -> None:
        path = self._path
        if path is None:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self._rows), encoding="utf-8")
            os.replace(temporary, path)
        except OSError:
            logger.exception("Could not save model history to %s", path)