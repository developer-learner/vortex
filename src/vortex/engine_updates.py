"""Check for and install newer engine versions."""

import logging
import threading
from collections.abc import Callable

from .engine_install import install_engine
from .engine_versions import Engine, EngineVersion, read_versions

__all__ = ["EngineBusy", "EngineUpdates"]

log = logging.getLogger(__name__)

ENGINES: tuple[Engine, ...] = (
    Engine(
        name="llama.cpp",
        title="llama.cpp",
        runtime="llama",
        package="llama.cpp",
        folder="llama.cpp",
    ),
    Engine(
        name="whisper.cpp",
        title="whisper.cpp",
        runtime="whisper",
        package="whisper.cpp",
        folder="whisper.cpp",
    ),
)


class EngineBusy(RuntimeError):
    """Raised when an update cannot start because another operation is running."""


class EngineUpdates:
    """Manage scanning and updating of engine versions."""

    def __init__(
        self,
        in_use: Callable[[Engine], list[str]],
        versions: Callable[..., list[EngineVersion]] = read_versions,
        install: Callable[[EngineVersion], None] = install_engine,
        wait_seconds: float = 5.0,
    ) -> None:
        self._in_use = in_use
        self._versions = versions
        self._install = install
        self._wait_seconds = wait_seconds

        self._lock = threading.Lock()
        self._activity: str = ""
        self._error: str | None = None
        self._scanned: bool = False
        self._found: dict[str, EngineVersion] = {}
        self._status: dict[str, str] = {}
        self._message: dict[str, str] = {}
        self._held: str | None = None
        self._event = threading.Event()

    def view(self) -> dict:
        with self._lock:
            engines = []
            for engine in ENGINES:
                version = self._found.get(engine.name)
                if version is not None:
                    engines.append({
                        "name": engine.name,
                        "title": engine.title,
                        "current": version.current,
                        "latest": version.latest,
                        "newer": version.newer,
                        "status": self._status.get(engine.name, ""),
                        "message": self._message.get(engine.name, ""),
                    })
            return {
                "activity": self._activity,
                "scanned": self._scanned,
                "error": self._error,
                "engines": engines,
            }

    def installing(self) -> Engine | None:
        with self._lock:
            if self._held is None:
                return None
            for engine in ENGINES:
                if engine.name == self._held:
                    return engine
            return None

    def scan(self) -> None:
        with self._lock:
            self._activity = "scan"
            self._error = None
            self._event.clear()

        def _run_scan() -> None:
            try:
                result = self._versions(refresh=True)
                with self._lock:
                    self._found = {v.name: v for v in result}
                    self._scanned = True
            except Exception as exc:
                log.exception("scan failed")
                with self._lock:
                    self._error = str(exc)
            finally:
                with self._lock:
                    self._activity = ""

        thread = threading.Thread(target=_run_scan, daemon=True)
        thread.start()

    def start(self, names: list[str]) -> None:
        with self._lock:
            if not names:
                raise ValueError("no newer version found for any of the requested engines")
            for name in names:
                version = self._found.get(name)
                if version is None or not version.newer:
                    raise ValueError(f"no newer version found for {name}")
            if self._activity != "":
                raise EngineBusy("a scan is running" if self._activity == "scan" else "an update is running")
            self._activity = "update"
            self._error = None
            for name in ENGINES:
                self._status[name.name] = ""
                self._message[name.name] = ""
            for name in names:
                self._status[name] = "queued"
            self._event.clear()

        def _run_update() -> None:
            remaining = list(names)
            try:
                while remaining:
                    still_waiting: list[str] = []
                    for name in remaining:
                        if self._event.is_set():
                            break
                        matched_engine: Engine = next(e for e in ENGINES if e.name == name)
                        version = self._found[name]
                        try:
                            with self._lock:
                                self._held = name
                            users = self._in_use(matched_engine)
                            if users:
                                with self._lock:
                                    self._status[name] = "waiting"
                                    self._message[name] = "in use by " + ", ".join(users)
                                still_waiting.append(name)
                                continue
                            with self._lock:
                                self._status[name] = "updating"
                            self._install(version)
                            refreshed = self._versions(refresh=False)
                            refreshed_map = {v.name: v for v in refreshed}
                            if name not in refreshed_map:
                                with self._lock:
                                    self._status[name] = "failed"
                                    self._message[name] = "it can no longer be found"
                            else:
                                new_version = refreshed_map[name]
                                if new_version.newer:
                                    with self._lock:
                                        self._status[name] = "failed"
                                        self._message[name] = f"still at {new_version.current}"
                                else:
                                    with self._lock:
                                        self._found[name] = new_version
                                        self._status[name] = "updated"
                                        self._message[name] = ""
                        except Exception as exc:
                            log.exception("update failed for %s", name)
                            with self._lock:
                                self._status[name] = "failed"
                                self._message[name] = str(exc)
                        finally:
                            with self._lock:
                                self._held = None
                    remaining = still_waiting
                    if remaining and not self._event.is_set():
                        self._event.wait(self._wait_seconds)
            finally:
                with self._lock:
                    if self._event.is_set():
                        for name in remaining:
                            self._status[name] = ""
                            self._message[name] = ""
                    self._activity = ""

        thread = threading.Thread(target=_run_update, daemon=True)
        thread.start()

    def cancel(self) -> None:
        self._event.set()