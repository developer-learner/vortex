"""Process lifecycle: spawn, ready-probe, terminate, sidecar identity.

All the lessons are re-homed here (see docs/GLOSSARY.md); the single-owner
invariant is the spine:

- Every port a catalog entry declares is owned by exactly one process.
- modelmux terminates only processes ITS sidecars identify (PID + start-time).
- A process occupying a configured port that modelmux cannot identify is
  NEVER claimed, terminated, or evicted-on-load — it refuses instead.
"""

from __future__ import annotations

import enum
import json
import logging
import os
import signal
import subprocess
import time
from collections.abc import Callable, Iterable
from pathlib import Path

import httpx
import psutil  # type: ignore[import-untyped]

from .catalog import Catalog, CatalogEntry
from .seal import sealed_command

logger = logging.getLogger(__name__)

READY_TIMEOUT_SECONDS = 600
TERMINATE_GRACE_SECONDS = 5
POLL_INTERVAL_SECONDS = 0.25
SIDECAR_TOLERANCE_SECONDS = 1.0


class _ScanState(enum.Enum):
    """Sentinel: the port scan could not be completed (unreadable processes).

    An enum member (not a bare object) so that ``x is SCAN_UNKNOWN`` narrows
    the union away under mypy — the runtime guards were always present; this
    lets the type checker see them.
    """

    UNKNOWN = "unknown"


SCAN_UNKNOWN = _ScanState.UNKNOWN


def _scan_ports(ports: Iterable[int], retries: int = 2) -> dict[int, int | None | _ScanState]:
    """Find the listener on each port in one walk over the processes.

    Per port: the listener's pid, None when a CLEAN scan found no listener, or
    SCAN_UNKNOWN when some processes were unreadable and no listener was
    found. An incomplete scan must never be reported as "empty": transient
    per-process psutil failures under memory pressure are how a live model
    silently flapped to "unloaded" (2026-08-18 anomaly class).
    """
    found: dict[int, int | None | _ScanState] = {}
    missing = set(ports)
    for attempt in range(retries + 1):
        errored = 0
        for proc in psutil.process_iter(["pid"]):
            if not missing:
                break
            try:
                for conn in proc.net_connections(kind="inet"):
                    if conn.status == psutil.CONN_LISTEN and conn.laddr.port in missing:
                        found[conn.laddr.port] = proc.pid
                        missing.discard(conn.laddr.port)
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                # AccessDenied: another user's process — cannot be the model
                # (modelmux spawns as the current user); permanent on macOS,
                # not incompleteness. NoSuchProcess: exited mid-scan; it is
                # gone, so it cannot hold the port. Both are safe to skip.
                continue
            except psutil.Error:
                # Transient syscall failure on a visible process: this scan
                # may have missed the model — count it as incompleteness.
                errored += 1
                continue
        if not missing or errored == 0:
            return found | dict.fromkeys(missing)
        if attempt < retries:
            logger.warning(
                "port scan incomplete for %s (%d process(es) unreadable) — retry %d/%d",
                sorted(missing), errored, attempt + 1, retries,
            )
            time.sleep(POLL_INTERVAL_SECONDS)
    logger.warning(
        "port scan still incomplete for %s after %d attempt(s) — reporting unknown; "
        "callers must fail closed",
        sorted(missing), retries + 1,
    )
    return found | dict.fromkeys(missing, SCAN_UNKNOWN)


def _scan_port(port: int, retries: int = 2) -> int | None | _ScanState:
    """The one-port form of _scan_ports."""
    return _scan_ports([port], retries)[port]


def _find_listening_pid(port: int) -> int | None:
    """Binary view of _scan_port (tests, diagnostics, port-free polling).

    An incomplete scan is reported as None here — safe only for "is the port
    free" polling, never for state decisions (use _scan_port / occupying_pid).
    """
    result = _scan_port(port)
    return None if result is SCAN_UNKNOWN else result


def as_pid(result: int | None | _ScanState) -> int | None:
    """API-facing view of a scan result: an incomplete scan shows no occupant."""
    return None if result is SCAN_UNKNOWN else result


def _process_start_time(pid: int) -> float | None:
    try:
        return psutil.Process(pid).create_time()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None


def _responds_ready(ready_url: str) -> bool:
    try:
        return httpx.get(ready_url, timeout=2).status_code == 200
    except Exception:  # noqa: BLE001 — probe must swallow any connection failure
        return False


class LoadFailureError(RuntimeError):
    """Permanent load failure reported by the runtime; fail fast."""


def _extract_error_reason(resp: httpx.Response) -> str:
    """Concise reason from a non-200 response, falling back to HTTP status."""
    try:
        body = resp.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            message = error.get("message")
            if isinstance(message, str) and message.strip():
                return message.strip()
        if isinstance(error, str) and error.strip():
            return error.strip()
        for key in ("detail", "message"):
            value = body.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    text = resp.text.strip()
    if text:
        return text[:300]
    return f"HTTP {resp.status_code}"


ANNEAL_ATTEMPTS = 3
ANNEAL_RETRY_DELAY_SECONDS = 0.5


def _anneal_probe(chat_endpoint: str, model_id: str) -> bool:
    """A real inference anneal: the runtime must serve a 1-token completion.

    Endpoints that answer /v1/models across the load (llama-server returns
    200 while weights still load) must not count as ready until a completion
    actually succeeds — otherwise the first client chat receives the
    upstream's 503 Loading model (finding #1, D-174).

    Bounded retry: a transport-level blip (connection reset the instant the
    listener comes up) must not fail an otherwise-loaded model's readiness
    cycle. Only EXCEPTIONS retry — a non-200 answer (503 Loading model) is
    the upstream speaking and stays a single-shot False, so the spawn loop's
    own polling cadence, not this probe, governs load waits.
    """
    for attempt in range(ANNEAL_ATTEMPTS):
        try:
            resp = httpx.post(
                chat_endpoint,
                json={
                    "model": model_id,
                    "messages": [{"role": "user", "content": "ping"}],
                    "max_tokens": 1,
                    "stream": False,
                },
                timeout=5,
            )
            if resp.status_code == 200:
                body = resp.json()
                return bool(body.get("choices"))
            if resp.status_code in {429, 502, 503, 504}:
                return False
            if resp.status_code >= 400:
                reason = _extract_error_reason(resp)
                lowered = reason.lower()
                if (
                    resp.status_code == 409
                    and "loading" in lowered
                    and not any(
                        word in lowered
                        for word in (
                            "fail",
                            "error",
                            "unsupported",
                            "cannot",
                            "invalid",
                            "unable",
                        )
                    )
                ):
                    return False
                raise LoadFailureError(reason)
            return False
        except LoadFailureError:
            raise
        except Exception:  # noqa: BLE001 — probe must swallow any failure
            if attempt == ANNEAL_ATTEMPTS - 1:
                return False
            time.sleep(ANNEAL_RETRY_DELAY_SECONDS)
    return False


class SidecarStore:
    """PID + start-time record per entry; survives modelmux restarts."""

    def __init__(self, dir_: Path) -> None:
        self.dir = dir_

    def _path(self, public_id: str) -> Path:
        return self.dir / f"{public_id}.json"

    def write(self, entry: CatalogEntry, process: subprocess.Popen) -> None:
        start_time = _process_start_time(process.pid)
        if start_time is None:
            logger.warning("no start-time for pid %s — sidecar skipped", process.pid)
            return
        self.dir.mkdir(parents=True, exist_ok=True)
        record = {
            "pid": process.pid,
            "start_time": start_time,
            "public_id": entry.public_id,
            "port": entry.port,
        }
        tmp = f"{self._path(entry.public_id)}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(record, f)
        os.replace(tmp, self._path(entry.public_id))

    def read(self, public_id: str) -> dict | None:
        try:
            with open(self._path(public_id), encoding="utf-8") as f:
                record = json.load(f)
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            # Present but unreadable: a transient I/O failure must not read as
            # "no sidecar record" (that path 409s a live, byte-exact model).
            # Callers fail closed either way; the log distinguishes the cases.
            logger.warning(
                "sidecar %s present but unreadable (transient I/O?) — "
                "treating as unidentified",
                public_id,
            )
            return None
        return record if isinstance(record, dict) else None

    def drop(self, public_id: str) -> None:
        try:
            self._path(public_id).unlink()
        except OSError:
            pass

    def identify_failure(self, public_id: str, pid: int) -> str | None:
        """Why the sidecar does NOT identify pid, or None if it does."""
        record = self.read(public_id)
        if not record:
            return "no sidecar record"
        if record.get("pid") != pid:
            return f"sidecar pid {record.get('pid')!r} != occupant {pid}"
        recorded = record.get("start_time")
        if not isinstance(recorded, (int, float)):
            return "sidecar start_time malformed"
        actual = _process_start_time(pid)
        if actual is None:
            return "occupant start-time unavailable (transient probe failure?)"
        if abs(actual - recorded) >= SIDECAR_TOLERANCE_SECONDS:
            return (
                f"start-time mismatch (recorded {recorded}, live {actual}, "
                f"delta {abs(actual - recorded):.3f}s)"
            )
        return None

    def identifies(self, public_id: str, pid: int) -> bool:
        return self.identify_failure(public_id, pid) is None


def _has_exited(pid: int) -> bool:
    """Whether pid is finished: gone, or a zombie its parent has not reaped.

    Signal 0 succeeds on a zombie, so it cannot tell an exited model from a
    running one. An unreadable process counts as still running.
    """
    try:
        return psutil.Process(pid).status() == psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return True
    except psutil.Error:
        return False


def _wait_for_exit(pid: int, seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if _has_exited(pid):
            return True
        time.sleep(POLL_INTERVAL_SECONDS)
    return _has_exited(pid)


def _terminate_pid(pid: int) -> None:
    """SIGINT, the full grace period, then SIGKILL; returns once pid exits."""
    try:
        os.kill(pid, signal.SIGINT)
        if _wait_for_exit(pid, TERMINATE_GRACE_SECONDS):
            return
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        return
    if not _wait_for_exit(pid, TERMINATE_GRACE_SECONDS):
        logger.warning("pid %s still present after SIGKILL", pid)


def _reap(proc: subprocess.Popen | None) -> None:
    """Collect an exited child's status so it does not linger as a zombie."""
    if proc is not None:
        proc.poll()


def _children_of(pid: int) -> list[psutil.Process]:
    try:
        return psutil.Process(pid).children(recursive=True)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return []


def _terminate_process_group(pid: int) -> None:
    """Stop the tracked process, then any descendant it left behind.

    The tracked process goes first: a supervisor (Splash) closes its own
    helpers, which ignore SIGINT, so signalling them first costs a full grace
    period each and kills them mid-work. Descendants are listed beforehand
    because an orphan can no longer be found through its parent, and one left
    running may still hold the port. is_running() is False for a reused pid.
    """
    children = _children_of(pid)
    _terminate_pid(pid)
    for child in children:
        if child.is_running():
            _terminate_pid(child.pid)


class Lifecycle:
    """Owns spawn/terminate for the catalog, driven by an operation store."""

    def __init__(self, catalog: Catalog, sidecars: SidecarStore,
                  ready_timeout: Callable[[], float] = lambda: READY_TIMEOUT_SECONDS) -> None:
        self.catalog = catalog
        self.sidecars = sidecars
        self.ready_timeout = ready_timeout
        self.processes: dict[str, subprocess.Popen | None] = {}
        self._last_status: dict[str, str] = {}
        self._verified: set[str] = set()

    def occupying_pid(self, entry: CatalogEntry) -> int | None | _ScanState:
        return _scan_port(entry.port)

    def occupying_pids(
        self, entries: Iterable[CatalogEntry]
    ) -> dict[str, int | None | _ScanState]:
        """occupying_pid for many entries, by public_id, from one fresh scan."""
        ports = {e.public_id: e.port for e in entries}
        found = _scan_ports(ports.values())
        return {public_id: found[port] for public_id, port in ports.items()}

    def owner_status(self, entry: CatalogEntry, pid: int | None | _ScanState) -> str:
        """'ready' | 'unidentified' | 'foreign' | 'unloaded' for a port."""
        if pid is SCAN_UNKNOWN:
            # Incomplete scan: never flip state on evidence we couldn't
            # gather — hold the last known status (2026-08-18 anomaly class).
            previous = self._last_status.get(entry.public_id)
            logger.warning(
                "%s: port %d scan incomplete — holding status %r",
                entry.public_id, entry.port, previous or "unknown",
            )
            return previous or "unloaded"
        if pid is None:
            status = "unloaded"
            reason = ""
        elif self.sidecars.identifies(entry.public_id, pid):
            status = "ready"
            reason = ""
        else:
            # We spawned it but never wrote a sidecar? Only case: crashed on write.
            proc = self.processes.get(entry.public_id)
            if proc is not None and proc.pid == pid:
                status = "ready"
                reason = ""
            else:
                status = "unidentified"
                reason = (
                    f" ({self.sidecars.identify_failure(entry.public_id, pid)})"
                )
        previous = self._last_status.get(entry.public_id)
        if previous != status:
            logger.info(
                "%s state flip: %s -> %s%s",
                entry.public_id,
                previous or "unknown",
                status,
                reason,
            )
            self._last_status[entry.public_id] = status
        return status

    def _harmonic_ready(self, entry: CatalogEntry) -> bool:
        """Port ownership PLUS a 200 on /v1/models PLUS a real completion."""
        return _responds_ready(entry.ready_url) and _anneal_probe(
            entry.chat_endpoint, entry.upstream_alias or entry.public_id
        )

    def is_verified(self, entry: CatalogEntry) -> bool:
        """Whether a load/adopt THIS session confirmed the entry serves inference.

        Truthful readiness (finding #1): structural port ownership is not enough
        to advertise 'ready' — an identified process can answer /v1/models while
        its inference path still 503s (the phantom-ready class, D-174). This flag
        is set only when an anneal completion actually succeeded, so a caller can
        gate 'ready' on it. It is a cheap in-memory check by design: steady-state
        reads consult it, they never re-probe the runtime.
        """
        return entry.public_id in self._verified

    def spawn(self, entry: CatalogEntry) -> tuple[subprocess.Popen | None, bool]:
        """Spawn the entry's launch command. Returns (process, became_ready).

        The single-owner invariant is enforced here: if the port is already
        held by a process we do NOT identify, spawning is refused.
        """
        occupant = self.occupying_pid(entry)
        if occupant is SCAN_UNKNOWN:
            raise PortConflictError(
                f"port {entry.port} scan incomplete — refusing to spawn "
                f"(cannot verify the port is free)",
                port=entry.port,
                pid=None,
            )
        if occupant is not None and not self.sidecars.identifies(entry.public_id, occupant):
            raise PortConflictError(
                f"port {entry.port} occupied by unidentified process {occupant} "
                f"— refusing ({self.sidecars.identify_failure(entry.public_id, occupant)})",
                port=entry.port,
                pid=occupant,
            )
        if occupant is not None:
            # Adoption is not free readiness: probe the inference path before
            # advertising an identified-but-possibly-wedged process as ready.
            if not self._harmonic_ready(entry):
                logger.warning(
                    "%s identified on :%d but not serving inference — not ready",
                    entry.public_id, entry.port,
                )
                self._verified.discard(entry.public_id)
                return None, False
            logger.info("%s already serving on :%d — adopting", entry.public_id, entry.port)
            self._verified.add(entry.public_id)
            return None, True

        command = sealed_command(entry)
        proc = subprocess.Popen(
            command,
            cwd=None if command == entry.launch_command else "/",  # the folder Vortex runs in is closed to a sealed engine
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.processes[entry.public_id] = proc
        self.sidecars.write(entry, proc)
        deadline = time.monotonic() + self.ready_timeout()
        while time.monotonic() < deadline:
            try:
                harmonic_ready = self._harmonic_ready(entry)
            except LoadFailureError:
                self._cleanup_failed_spawn(entry, proc)
                raise
            if (
                self.owner_status(entry, self.occupying_pid(entry)) == "ready"
                and harmonic_ready
            ):
                self._verified.add(entry.public_id)
                return proc, True
            if proc.poll() is not None:
                rc = proc.returncode
                self._cleanup_failed_spawn(entry, proc)
                raise SpawnError(f"{entry.public_id} exited early rc={rc}", rc=rc)
            time.sleep(POLL_INTERVAL_SECONDS)
        self._cleanup_failed_spawn(entry, proc)
        raise SpawnError(f"{entry.public_id} not ready within timeout", rc=None)

    def _cleanup_failed_spawn(self, entry: CatalogEntry, proc: subprocess.Popen) -> None:
        """A failed spawn must leave no Vortex-owned process or misleading sidecar,
        so a retry cannot adopt the failed runtime as ready. The process is one we
        started this session (positively ours), so terminating it never touches an
        unidentified occupant.
        """
        # Once poll() has reaped the child its pid may be reused by a stranger.
        if proc.poll() is None:
            _terminate_process_group(proc.pid)
            _reap(proc)
        self.processes[entry.public_id] = None
        self.sidecars.drop(entry.public_id)
        self._verified.discard(entry.public_id)

    def terminate(self, entry: CatalogEntry) -> bool:
        """Terminate the entry's process IF positively identified; else False."""
        occupant = self.occupying_pid(entry)
        if occupant is SCAN_UNKNOWN:
            # Incomplete scan: the port may still hold a live model — never
            # drop the sidecar or report "already unloaded" on unknown.
            logger.warning(
                "refusing to terminate %s: port %d scan incomplete",
                entry.public_id, entry.port,
            )
            return False
        if occupant is None:
            # Pre-bind: no listener yet, but a verified sidecar may still
            # name a live process (e.g. still starting). Force-restart it.
            record = self.sidecars.read(entry.public_id)
            if record and isinstance(record.get("pid"), int) and isinstance(record.get("start_time"), (int, float)):
                pid = record["pid"]
                start_time = record["start_time"]
                try:
                    proc = psutil.Process(pid)
                    if proc.status() != psutil.STATUS_ZOMBIE and abs(proc.create_time() - start_time) <= 2.0:
                        proc.terminate()
                        try:
                            proc.wait(timeout=TERMINATE_GRACE_SECONDS)
                        except psutil.TimeoutExpired:
                            proc.kill()
                            try:
                                proc.wait(timeout=5.0)
                            except psutil.NoSuchProcess:  # already gone after SIGKILL
                                pass
                            except psutil.TimeoutExpired:  # still present after SIGKILL
                                logger.warning("pid %s still present after SIGKILL", pid)
                        self.processes[entry.public_id] = None
                        self.sidecars.drop(entry.public_id)
                        self._verified.discard(entry.public_id)
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error):
                    pass  # unverified / gone — fall through to stale-sidecar cleanup
            self.processes[entry.public_id] = None
            self.sidecars.drop(entry.public_id)
            self._verified.discard(entry.public_id)
            return False
        if not self.sidecars.identifies(entry.public_id, occupant):
            logger.warning("refusing to terminate unidentified pid %s on :%d", occupant, entry.port)
            return False
        _terminate_process_group(occupant)
        _reap(self.processes.get(entry.public_id))
        self.processes[entry.public_id] = None
        self.sidecars.drop(entry.public_id)
        self._verified.discard(entry.public_id)
        return True


class PortConflictError(Exception):
    def __init__(self, message: str, *, port: int, pid: int | None) -> None:
        super().__init__(message)
        self.port = port
        self.pid = pid


def log_stale_sidecars(sidecars: SidecarStore, catalog: Catalog) -> None:
    """Boot-time reconciliation: warn on sidecars whose process is gone or
    was replaced (e.g. after a machine reboot) — never delete, only report."""
    known = {e.public_id for e in catalog.entries}
    if not sidecars.dir.is_dir():
        return
    for path in sorted(sidecars.dir.glob("*.json")):
        public_id = path.stem
        record = sidecars.read(public_id)
        if record is None:
            logger.warning("stale sidecar %s: unreadable", path.name)
            continue
        pid = record.get("pid")
        if pid is None:
            logger.warning("stale sidecar %s: no pid recorded", path.name)
            continue
        if _process_start_time(pid) is None:
            logger.warning(
                "stale sidecar %s: pid %s no longer running (reboot or exit?)",
                path.name,
                pid,
            )
        elif public_id not in known:
            logger.warning("sidecar %s: unknown public_id, not in catalog", path.name)


class SpawnError(Exception):
    def __init__(self, message: str, *, rc: int | None) -> None:
        super().__init__(message)
        self.rc = rc