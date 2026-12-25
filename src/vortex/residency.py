"""Residency tracking for model engines."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterable

from .catalog import CatalogEntry
from .context_limits import Occupant, OccupantOf
from .context_probe import _fetch_json
from .lifecycle import SCAN_UNKNOWN

logger = logging.getLogger(__name__)


def model_in_memory(entry: CatalogEntry) -> bool | None:
    """Check if a model is resident in memory via engine-specific endpoints."""
    if entry.engine not in ("omlx", "mlx-dflash2"):
        return None
    base_url = entry.chat_endpoint.removesuffix("/v1/chat/completions")
    url = f"{base_url}/v1/models/status"
    raw_data = _fetch_json(url)
    if not isinstance(raw_data, dict):
        return None
    models = raw_data.get("models")
    if not isinstance(models, list):
        return None
    target_id = entry.upstream_alias or entry.public_id
    for model in models:
        if not isinstance(model, dict):
            continue
        if model.get("id") == target_id:
            loaded = model.get("loaded")
            is_loading = model.get("is_loading")
            if isinstance(loaded, bool):
                if not loaded and isinstance(is_loading, bool) and is_loading:
                    return None
                return loaded
            return None
    return None


class Residency:
    """Tracks which models are resident in memory across catalog entries."""

    def __init__(
        self,
        read: Callable[[CatalogEntry], bool | None] = model_in_memory,
        interval: float = 5.0,
    ) -> None:
        self._read = read
        self._interval = interval
        self._state: dict[str, tuple[int, bool | None]] = {}
        self._stop_event = threading.Event()

    def check(self, entries: Iterable[CatalogEntry], occupant: OccupantOf) -> None:
        """Update residency state for each entry based on its occupant."""
        for entry in entries:
            pid = occupant(entry)
            if isinstance(pid, int):
                try:
                    answer = self._read(entry)
                except Exception:
                    logger.exception("Error reading residency for %s", entry.public_id)
                    answer = None
                self._state[entry.public_id] = (pid, answer)

    def view(self, entry: CatalogEntry, pid: Occupant) -> bool | None:
        """Return the stored residency answer for this entry and pid."""
        record = self._state.get(entry.public_id)
        if record is None:
            return None
        stored_pid, answer = record
        if pid == stored_pid or pid is SCAN_UNKNOWN:
            return answer
        return None

    def start(
        self, entries: Callable[[], list[CatalogEntry]], occupant: OccupantOf
    ) -> None:
        """Start a daemon thread that periodically checks residency."""

        def poll_loop() -> None:
            while not self._stop_event.is_set():
                try:
                    self.check(entries(), occupant)
                except Exception:
                    logger.exception("Error in residency poll loop")
                self._stop_event.wait(self._interval)

        thread = threading.Thread(target=poll_loop, daemon=True)
        thread.start()

    def stop(self) -> None:
        """Signal the polling thread to stop."""
        self._stop_event.set()