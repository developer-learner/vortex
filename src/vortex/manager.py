"""Vortex manager: load/unload orchestration, eviction, state aggregation."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterable, Mapping

from .catalog import Catalog, CatalogEntry
from .context_limits import Occupant
from .lifecycle import (
    SCAN_UNKNOWN,
    Lifecycle,
    PortConflictError,
    SpawnError,
)
from .operations import OperationStore

# Admission budget in GiB — see Manager.admits (CEO ruling 2026-10-11).
ADMISSION_BUDGET_GIB = 107.0

logger = logging.getLogger(__name__)

# Who holds each entry's port, by public_id, as one scan saw it.
Occupants = Mapping[str, Occupant]


class MemoryConflict(Exception):
    """A load the admission budget cannot cover."""
    def __init__(
        self,
        required_gb: float | None,
        candidates: list[str],
        uncertain: list[str] | None = None,
    ) -> None:
        self.required_gb = required_gb
        self.candidates = candidates
        self.uncertain = uncertain or []
        total_required = (
            f"~{required_gb:.0f} GB" if required_gb is not None else "unknown size"
        )
        if candidates:
            message = (
                f"loading needs {total_required}; {len(candidates)} loaded model(s) "
                f"would need eviction: {', '.join(candidates)}"
            )
        else:
            message = (
                f"loading needs {total_required}; not enough memory is free and "
                f"nothing loaded can be evicted — held by a process Vortex cannot "
                f"identify: {', '.join(self.uncertain)}"
            )
        super().__init__(message)


class BusyError(Exception):
    """A different model mutation already owns the single operation slot."""

    def __init__(self, operation: str, kind: str, public_id: str) -> None:
        self.operation = operation
        self.kind = kind
        self.public_id = public_id
        super().__init__(
            f"{kind} for {public_id!r} is already in progress "
            f"(operation {operation})"
        )


class Manager:
    """Owns admission, one async mutation slot, and eviction decisions."""

    def __init__(
        self,
        catalog: Catalog,
        lifecycle: Lifecycle,
        ops: OperationStore,
        on_ready: Callable[[CatalogEntry], None] | None = None,
        scan_all: Callable[[Iterable[CatalogEntry]], Occupants] | None = None,
    ) -> None:
        self.catalog = catalog
        self.lifecycle = lifecycle
        self.ops = ops
        self._slot_lock = threading.Lock()
        self._on_ready = on_ready
        self._scan_all = scan_all

    def occupants(self) -> Occupants:
        """A fresh look at every port; never kept beyond the calling request."""
        entries = list(self.catalog.entries)
        if self._scan_all is not None:
            return self._scan_all(entries)
        return {e.public_id: self.lifecycle.occupying_pid(e) for e in entries}

    def occupied_entries(self) -> list[CatalogEntry]:
        occupants = self.occupants()
        return [e for e in self.catalog.entries if occupants.get(e.public_id) is not None]

    def all_ready(self, occupants: Occupants | None = None) -> list[CatalogEntry]:
        """Entries held by our identified process — i.e. consuming their estimated
        RAM. This is the admission/eviction accounting set: it must include a
        restart-surviving runtime that is running but not yet verified this
        session, or memory would be undercounted. NOT the client-facing set —
        see client_ready(). An entry missing from occupants was added after the
        scan, so its port is unknown, not free."""
        occupants = self.occupants() if occupants is None else occupants
        out = []
        for e in self.catalog.entries:
            pid = occupants.get(e.public_id, SCAN_UNKNOWN)
            if self.lifecycle.owner_status(e, pid) == "ready":
                out.append(e)
        return out

    def client_ready(self) -> list[CatalogEntry]:
        """Entries a load/adopt verified to serve inference this session — the set
        advertised to clients (/v1/models). A subset of all_ready(): an identified
        process consuming RAM is not advertised until its inference path is
        confirmed (truthful readiness, finding #1)."""
        return [e for e in self.all_ready() if self.lifecycle.is_verified(e)]

    def entry_state(
        self, entry: CatalogEntry, active_op: str | None, occupants: Occupants | None = None
    ) -> str:
        """Pass occupants scanned AFTER active_op was read: a load that ends in
        between would otherwise look unloaded."""
        if occupants is None:
            pid = self.lifecycle.occupying_pid(entry)
        else:
            pid = occupants.get(entry.public_id, SCAN_UNKNOWN)
        if active_op:
            op = self.ops.get(active_op)
            # Guard: an op for a DIFFERENT entry must not color this entry's
            # state (callers pass ops.active_for(entry.public_id); this keeps
            # the contract safe if a future caller passes an unfiltered id).
            if op is not None and op.public_id == entry.public_id:
                return op.state
        status = self.lifecycle.owner_status(entry, pid)
        verified = status == "ready" and self.lifecycle.is_verified(entry)
        return "ready" if verified else "unloaded"

    def eviction_required(self, entry: CatalogEntry) -> list[CatalogEntry]:
        """Loaded models that would need eviction for this entry, or []."""
        occupants = self.occupants()
        if self.admits(entry, occupants):
            return []
        return self.all_ready(occupants)

    def uncertain_entries(
        self, entry: CatalogEntry, occupants: Occupants | None = None
    ) -> list[CatalogEntry]:
        occupants = self.occupants() if occupants is None else occupants
        loaded_ids = {e.public_id for e in self.all_ready(occupants)}
        out: list[CatalogEntry] = []
        for e in self.catalog.entries:
            if e.public_id == entry.public_id or e.public_id in loaded_ids:
                continue
            pid = occupants.get(e.public_id, SCAN_UNKNOWN)
            if pid is SCAN_UNKNOWN or (
                pid is not None and self.lifecycle.owner_status(e, pid) != "ready"
            ):
                out.append(e)
        return out

    def admits(self, entry: CatalogEntry, occupants: Occupants | None = None) -> bool:
        if entry.ram_estimate_gb is None or not entry.exclusive:
            return True
        occupants = self.occupants() if occupants is None else occupants
        ready = self.all_ready(occupants)
        if any(e.public_id == entry.public_id for e in ready):
            return True
        used = sum((e.ram_estimate_gb or 0) for e in ready)
        used += sum((e.ram_estimate_gb or 0) for e in self.uncertain_entries(entry, occupants))
        # Flat 107 GiB usable ceiling (CEO 2026-10-11), replacing the
        # 80%-of-host-total guess: the 128 GB machine minus the OS and
        # GPU-runtime floor, in the same GiB units as the catalog estimates.
        available = max(0.0, ADMISSION_BUDGET_GIB - used)
        return entry.ram_estimate_gb <= available

    def load(self, public_id: str) -> dict:
        entry = self.catalog.by_public_id(public_id)
        if entry is None:
            raise LookupError(f"no catalog entry for {public_id!r}")

        with self._slot_lock:
            existing = self._existing_or_busy("load", public_id)
            if existing is not None:
                return existing
            if not self.admits(entry):
                raise MemoryConflict(
                    entry.ram_estimate_gb,
                    [e.public_id for e in self.eviction_required(entry)],
                    [e.public_id for e in self.uncertain_entries(entry)],
                )
            self._preflight_load(entry)
            op_id = self.ops.create("load", public_id)
            self.ops.update(op_id, state="loading", phase="spawning")

        def _work() -> None:
            try:
                _process, ready = self.lifecycle.spawn(entry)
                if not ready:
                    raise SpawnError(f"{public_id} did not become ready", rc=None)
                self._announce_ready(entry)
                self.ops.update(op_id, state="ready", phase="done", message="serving")
            except PortConflictError as exc:
                self.ops.update(op_id, state="error", phase="refused", message=str(exc))
            except SpawnError as exc:
                self.ops.update(op_id, state="error", phase="failed", message=str(exc))
            except Exception as exc:  # noqa: BLE001 — the operation must never die silently
                self.ops.update(op_id, state="error", phase="failed", message=str(exc))

        threading.Thread(target=_work, daemon=True).start()
        return {"operation": op_id, "model": public_id}

    def unload(self, public_id: str) -> dict:
        entry = self.catalog.by_public_id(public_id)
        if entry is None:
            raise LookupError(f"no catalog entry for {public_id!r}")

        with self._slot_lock:
            existing = self._existing_or_busy("unload", public_id)
            if existing is not None:
                return existing
            op_id = self.ops.create("unload", public_id)
            self.ops.update(op_id, state="unloading", phase="terminating")

        def _work() -> None:
            try:
                stopped = self.lifecycle.terminate(entry)
                if stopped:
                    self.ops.update(op_id, state="unloaded", phase="done")
                else:
                    self.ops.update(
                        op_id,
                        state="error",
                        phase="refused",
                        message="unidentified process",
                    )
            except Exception as exc:  # noqa: BLE001 — the operation must never die silently
                self.ops.update(op_id, state="error", phase="failed", message=str(exc))

        threading.Thread(target=_work, daemon=True).start()
        return {"operation": op_id, "model": public_id}

    def _existing_or_busy(self, kind: str, public_id: str) -> dict | None:
        active = self.ops.active()
        if active is None:
            return None
        if active.kind == kind and active.public_id == public_id:
            return {"operation": active.id, "model": public_id}
        raise BusyError(active.id, active.kind, active.public_id)

    def _announce_ready(self, entry: CatalogEntry) -> None:
        if self._on_ready is not None:
            try:
                self._on_ready(entry)
            except Exception:
                logger.exception("on_ready callback failed")

    def _preflight_load(self, entry: CatalogEntry) -> None:
        """Reject unsafe port ownership before accepting an async operation."""
        occupant = self.lifecycle.occupying_pid(entry)
        if occupant is SCAN_UNKNOWN:
            raise PortConflictError(
                f"port {entry.port} scan incomplete — refusing to load "
                f"(cannot verify the port is free)",
                port=entry.port,
                pid=None,
            )
        if occupant is not None and not self.lifecycle.sidecars.identifies(
            entry.public_id, occupant
        ):
            raise PortConflictError(
                f"port {entry.port} occupied by unidentified process {occupant}",
                port=entry.port,
                pid=occupant,
            )
