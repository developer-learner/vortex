from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from .catalog import Catalog, CatalogEntry
from .context_estimate import estimated_limit
from .context_probe import reported_limit
from .lifecycle import SCAN_UNKNOWN, Lifecycle, _ScanState

"""Track context-window limits for catalog entries."""

logger = logging.getLogger(__name__)

Occupant = int | None | _ScanState
Reader = Callable[[CatalogEntry], int | None]
OccupantOf = Callable[[CatalogEntry], Occupant]


class ContextLimits:
    """Track context-window limits for catalog entries."""

    def __init__(
        self,
        read: Reader = reported_limit,
        estimate: Reader = estimated_limit,
        attempts: int = 3,
        retry_wait: float = 1.0,
    ) -> None:
        self._read = read
        self._estimate = estimate
        self._attempts = attempts
        self._retry_wait = retry_wait
        self._lock = threading.Lock()
        self._stored: dict[str, tuple[int, int]] = {}
        self._estimates: dict[tuple[str, str | None, tuple[str, ...]], int | None] = {}

    def remember(self, entry: CatalogEntry, occupant: OccupantOf) -> None:
        """Probe and store the context limit for *entry* via repeated checks."""
        for attempt in range(self._attempts):
            if attempt > 0:
                threading.Event().wait(self._retry_wait)
            occ = occupant(entry)
            if occ is None:
                return
            if not isinstance(occ, int):
                continue
            pid = occ
            try:
                limit = self._read(entry)
            except Exception:
                logger.exception("Failed to read context limit")
                limit = None
            if limit is not None:
                if occupant(entry) == pid:
                    with self._lock:
                        self._stored[entry.public_id] = (pid, limit)
                return

    def start(self, entry: CatalogEntry, occupant: OccupantOf) -> None:
        """Run :meth:`remember` in a daemon thread and return immediately."""
        threading.Thread(
            target=self.remember,
            args=(entry, occupant),
            daemon=True,
        ).start()

    def view(self, entry: CatalogEntry, pid: Occupant) -> tuple[int | None, str]:
        """Return the best known context limit and its source label."""
        with self._lock:
            stored = self._stored.get(entry.public_id)
        if stored is not None:
            stored_pid, limit = stored
            if (isinstance(pid, int) and pid == stored_pid) or pid is SCAN_UNKNOWN:
                return (limit, "reported")
        if entry.ctx_size is not None:
            return (entry.ctx_size, "catalog")
        key = (
            entry.public_id,
            entry.source_path,
            tuple(entry.launch_command),
        )
        with self._lock:
            if key not in self._estimates:
                try:
                    result: int | None = self._estimate(entry)
                except Exception:
                    logger.exception("Failed to estimate context limit")
                    result = None
                self._estimates[key] = result
            estimated = self._estimates[key]
            if estimated is not None:
                return (estimated, "estimated")
            return (None, "unknown")


def cover_running(
    limits: ContextLimits,
    catalog: Catalog,
    lifecycle: Lifecycle,
) -> None:
    """Start one daemon thread that covers all running catalog entries."""

    def _run() -> None:
        for entry in list(catalog.entries):
            limits.view(entry, None)
            pid = lifecycle.occupying_pid(entry)
            if isinstance(pid, int) and lifecycle.sidecars.identifies(
                entry.public_id, pid
            ):
                limits.start(entry, lifecycle.occupying_pid)

    threading.Thread(target=_run, daemon=True).start()