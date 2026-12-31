"""Frozen suite v101: fail fast on permanent load errors and allow forced restart (AC-141..AC-145)."""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import httpx
import psutil
import pytest
from fastapi.testclient import TestClient

from vortex import lifecycle
from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry
from vortex.engine_updates import EngineUpdates
from vortex.engine_versions import EngineVersion
from vortex.lifecycle import (
    Lifecycle,
    LoadFailureError,
    SidecarStore,
    _find_listening_pid,
)
from vortex.manager import Manager
from vortex.operations import OperationStore


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _entry(port: int, launch_command: list[str], public_id: str = "m1", runtime: str = "omlx") -> CatalogEntry:
    return CatalogEntry(
        public_id=public_id,
        runtime=runtime,
        engine=runtime,
        launch_command=launch_command,
        port=port,
        ready_url=f"http://127.0.0.1:{port}/v1/models",
        chat_endpoint=f"http://127.0.0.1:{port}/v1/chat/completions",
    )


def _error_server_command(port: int, status: int, payload: dict, count_file: Path) -> list[str]:
    """Launch a tiny HTTP server that 200s /v1/models and returns status/payload on chat."""
    code = (
        "import json, sys\n"
        "from http.server import BaseHTTPRequestHandler, HTTPServer\n"
        "from pathlib import Path\n"
        f"PORT, STATUS = {port}, {status}\n"
        f"PAYLOAD = {json.dumps(payload)!r}\n"
        f"COUNT_FILE = Path({str(count_file)!r})\n"
        "calls = [0]\n"
        "class H(BaseHTTPRequestHandler):\n"
        "    def do_GET(self):\n"
        "        data = json.dumps({'object': 'list', 'data': [{'id': 'm1'}]}).encode()\n"
        "        self.send_response(200); self.send_header('Content-Type', 'application/json')\n"
        "        self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)\n"
        "    def do_POST(self):\n"
        "        n = int(self.headers.get('Content-Length', '0'))\n"
        "        if n: self.rfile.read(n)\n"
        "        calls[0] += 1\n"
        "        COUNT_FILE.write_text(str(calls[0]), encoding='utf-8')\n"
        "        data = PAYLOAD.encode()\n"
        "        self.send_response(STATUS); self.send_header('Content-Type', 'application/json')\n"
        "        self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)\n"
        "    def log_message(self, *a): pass\n"
        "HTTPServer(('127.0.0.1', PORT), H).serve_forever()\n"
    )
    return [sys.executable, "-c", code]


def _ops_wait(ops: OperationStore, op_id: str, want: str, timeout: float = 15.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        snap = ops.snapshot(op_id)
        if snap is not None and snap["state"] == want:
            return snap
        time.sleep(0.05)
    raise AssertionError(f"operation {op_id} never reached {want!r}; last={ops.snapshot(op_id)!r}")


def _find_marked(marker: str) -> list[int]:
    pids: list[int] = []
    for p in psutil.process_iter(["pid", "cmdline", "status"]):
        try:
            if p.info.get("status") == psutil.STATUS_ZOMBIE:
                continue
            if marker in (p.info.get("cmdline") or []):
                pids.append(p.info["pid"])
        except psutil.Error:
            continue
    return pids


def _kill_marked(marker: str) -> None:
    for pid in _find_marked(marker):
        try:
            psutil.Process(pid).kill()
        except psutil.Error:
            continue


def test_anneal_fails_fast_on_409_cached_load_error(monkeypatch) -> None:
    """oMLX cached load failure (HTTP 409) raises LoadFailureError on the first probe (AC-141)."""
    calls: list[int] = []

    def conflict(url: str, **kwargs: object) -> httpx.Response:
        calls.append(1)
        return httpx.Response(409, json={"error": {"message": "Unsupported nvfp4 PLE layout"}})

    monkeypatch.setattr(lifecycle.httpx, "post", conflict)
    monkeypatch.setattr(lifecycle.time, "sleep", lambda _s: None)
    with pytest.raises(LoadFailureError, match="Unsupported nvfp4 PLE layout"):
        lifecycle._anneal_probe("http://127.0.0.1:9/v1/chat/completions", "broken-model")
    assert len(calls) == 1, "permanent 409 must not be retried"


def test_anneal_fails_fast_on_409_detail_and_plain_text(monkeypatch) -> None:
    """Error extraction handles both JSON detail and plain-text bodies (AC-141)."""
    monkeypatch.setattr(lifecycle.time, "sleep", lambda _s: None)
    seen: list[str] = []

    def detail_409(url: str, **_kw: object) -> httpx.Response:
        seen.append(url)
        return httpx.Response(409, json={"detail": "Incompatible quantization layout"})

    monkeypatch.setattr(lifecycle.httpx, "post", detail_409)
    with pytest.raises(LoadFailureError, match="Incompatible quantization layout"):
        lifecycle._anneal_probe("http://127.0.0.1:9/v1/chat/completions", "m-detail")

    def plain_409(url: str, **_kw: object) -> httpx.Response:
        seen.append(url)
        return httpx.Response(409, text="bad tensor header in weights")

    monkeypatch.setattr(lifecycle.httpx, "post", plain_409)
    with pytest.raises(LoadFailureError, match="bad tensor header in weights"):
        lifecycle._anneal_probe("http://127.0.0.1:9/v1/chat/completions", "m-plain")
    assert seen == ["http://127.0.0.1:9/v1/chat/completions"] * 2


@pytest.mark.parametrize("status", [400, 404, 422, 500])
def test_anneal_fails_fast_on_non_retryable_http_errors(monkeypatch, status: int) -> None:
    """Non-retryable 4xx/5xx load errors raise LoadFailureError in one call (AC-141)."""
    calls: list[int] = []

    def fail(url: str, **kwargs: object) -> httpx.Response:
        calls.append(1)
        return httpx.Response(status, json={"error": {"message": f"engine rejected ({status})"}})

    monkeypatch.setattr(lifecycle.httpx, "post", fail)
    monkeypatch.setattr(lifecycle.time, "sleep", lambda _s: None)
    with pytest.raises(LoadFailureError, match=f"engine rejected \\({status}\\)"):
        lifecycle._anneal_probe("http://127.0.0.1:9/v1/chat/completions", "m-err")
    assert len(calls) == 1


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (503, {"detail": "Loading model"}),
        (429, {"detail": "Too many requests"}),
        (502, {"detail": "Starting backend"}),
        (504, {"detail": "Warmup in progress"}),
        (409, {"detail": "Model is currently loading"}),
    ],
)
def test_anneal_keeps_retrying_transient_statuses_and_loading_409(
    monkeypatch, status: int, body: dict
) -> None:
    """Transient loading statuses return False so normal slow loading continues (AC-142)."""
    calls: list[int] = []

    def loading(url: str, **kwargs: object) -> httpx.Response:
        calls.append(1)
        return httpx.Response(status, json=body)

    monkeypatch.setattr(lifecycle.httpx, "post", loading)
    monkeypatch.setattr(lifecycle.time, "sleep", lambda _s: None)
    assert lifecycle._anneal_probe("http://127.0.0.1:9/v1/chat/completions", "slow-model") is False
    assert len(calls) == 1


def test_spawn_aborts_immediately_on_409_and_cleans_up(tmp_path: Path) -> None:
    """Lifecycle.spawn aborts quickly on 409 without waiting for ready_timeout and cleans up (AC-143)."""
    port = _free_port()
    sidecar_dir = tmp_path / "sidecars"
    count_file = tmp_path / "chat_calls.txt"
    cmd = _error_server_command(port, 409, {"error": {"message": "Unsupported nvfp4 PLE layout"}}, count_file)
    entry = _entry(port, cmd, public_id="bad-omlx")
    life = Lifecycle(Catalog(entries=[entry]), SidecarStore(sidecar_dir), ready_timeout=lambda: 60.0)

    t0 = time.monotonic()
    try:
        with pytest.raises(LoadFailureError, match="Unsupported nvfp4 PLE layout"):
            life.spawn(entry)
        elapsed = time.monotonic() - t0
        assert elapsed < 10.0, f"spawn waited {elapsed:.1f}s instead of failing fast"
        assert int(count_file.read_text(encoding="utf-8")) == 1, "must stop after the first 409 failure"
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and _find_listening_pid(port) is not None:
            time.sleep(0.05)
        assert _find_listening_pid(port) is None, "failed spawn left a process listening"
        assert SidecarStore(sidecar_dir).read("bad-omlx") is None, "failed spawn left a sidecar"
    finally:
        pid = _find_listening_pid(port)
        if pid is not None:
            try:
                psutil.Process(pid).kill()
            except psutil.Error:
                pass


def test_terminate_kills_verified_prebind_sidecar_and_spares_reused_pid(tmp_path: Path) -> None:
    """terminate() kills a verified pre-bind sidecar process and never kills an unrelated/reused PID (AC-145)."""
    sidecars = SidecarStore(tmp_path / "sidecars")
    p_owned = _free_port()
    p_reused = _free_port()
    e_owned = _entry(p_owned, [sys.executable, "-c", "import time; time.sleep(60)"], public_id="owned-prebind")
    e_reused = _entry(p_reused, [sys.executable, "-c", "import time; time.sleep(60)"], public_id="reused-pid")
    life = Lifecycle(Catalog(entries=[e_owned, e_reused]), sidecars)

    proc_owned = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    proc_unrelated = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        ps_unrelated = psutil.Process(proc_unrelated.pid)
        sidecars.write(e_owned, proc_owned)
        # Write a mismatched start_time on disk to simulate PID reuse by an unrelated process
        sidecars.write(e_reused, proc_unrelated)
        reused_files = [p for p in (tmp_path / "sidecars").iterdir() if "reused-pid" in p.name]
        assert len(reused_files) == 1
        rec = json.loads(reused_files[0].read_text(encoding="utf-8"))
        rec["start_time"] = ps_unrelated.create_time() - 300.0
        reused_files[0].write_text(json.dumps(rec), encoding="utf-8")

        assert life.terminate(e_owned) is True
        proc_owned.wait(timeout=5.0)
        assert proc_owned.poll() is not None, "verified pre-bind Vortex process must be killed"
        assert sidecars.read("owned-prebind") is None

        assert life.terminate(e_reused) is False
        assert proc_unrelated.poll() is None, "unrelated process with mismatched start_time must NOT be killed"
        assert sidecars.read("reused-pid") is None
    finally:
        for proc in (proc_owned, proc_unrelated):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5.0)


def test_terminate_force_kills_sigterm_ignoring_prebind_sidecar(tmp_path: Path) -> None:
    """terminate() escalates to SIGKILL and cleans sidecar when pre-bind process ignores SIGTERM (AC-145)."""
    sidecars = SidecarStore(tmp_path / "sidecars")
    port = _free_port()
    helper = (
        "import signal, time; "
        "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        "print('READY', flush=True); "
        "time.sleep(60)"
    )
    entry = _entry(port, [sys.executable, "-c", helper], public_id="sigterm-ign-prebind")
    life = Lifecycle(Catalog(entries=[entry]), sidecars)
    proc = subprocess.Popen(
        [sys.executable, "-c", helper],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert proc.stdout is not None
        assert proc.stdout.readline().strip() == "READY"
        sidecars.write(entry, proc)
        assert life.terminate(entry) is True
        proc.wait(timeout=5.0)
        assert proc.poll() is not None, "SIGTERM-ignoring pre-bind process must be force-killed"
        assert sidecars.read("sigterm-ign-prebind") is None, "sidecar must be removed after force-kill"
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5.0)


def test_manager_load_surfaces_failure_reason_and_frees_slot(tmp_path: Path) -> None:
    """A permanent load failure records its reason on the op, frees the slot, and lets another model load (AC-144)."""
    bad_port = _free_port()
    good_port = _free_port()
    count_file = tmp_path / "bad_calls.txt"
    bad_entry = _entry(
        bad_port,
        _error_server_command(bad_port, 409, {"error": {"message": "Unsupported nvfp4 PLE layout"}}, count_file),
        public_id="bad-model",
    )
    good_entry = _entry(
        good_port,
        [sys.executable, "-m", "tests.fake_server", str(good_port)],
        public_id="good-model",
        runtime="fake",
    )
    catalog = Catalog(entries=[bad_entry, good_entry])
    ops = OperationStore()
    life = Lifecycle(catalog, SidecarStore(tmp_path / "sidecars"), ready_timeout=lambda: 60.0)
    mgr = Manager(catalog, life, ops)

    try:
        t0 = time.monotonic()
        bad_op = mgr.load("bad-model")["operation"]
        snap = _ops_wait(ops, bad_op, "error", timeout=15.0)
        assert time.monotonic() - t0 < 10.0
        assert snap["phase"] == "failed"
        assert "Unsupported nvfp4 PLE layout" in (snap.get("message") or "")
        assert ops.active() is None, "slot must be free after permanent failure"

        good_op = mgr.load("good-model")["operation"]
        assert _ops_wait(ops, good_op, "ready", timeout=15.0)["state"] == "ready"
    finally:
        for p in (bad_port, good_port):
            pid = _find_listening_pid(p)
            if pid is not None:
                try:
                    psutil.Process(pid).kill()
                except psutil.Error:
                    pass


def test_manager_normal_slow_load_still_succeeds(tmp_path: Path) -> None:
    """Normal slow loading (repeated 503 Loading model responses) still reaches ready (AC-142)."""
    port = _free_port()
    entry = _entry(
        port,
        [sys.executable, "-m", "tests.fake_server", str(port), "4"],
        public_id="slow-ok",
        runtime="fake",
    )
    catalog = Catalog(entries=[entry])
    ops = OperationStore()
    life = Lifecycle(catalog, SidecarStore(tmp_path / "sidecars"), ready_timeout=lambda: 30.0)
    mgr = Manager(catalog, life, ops)
    try:
        op_id = mgr.load("slow-ok")["operation"]
        assert _ops_wait(ops, op_id, "ready", timeout=20.0)["state"] == "ready"
    finally:
        pid = _find_listening_pid(port)
        if pid is not None:
            try:
                psutil.Process(pid).kill()
            except psutil.Error:
                pass


def test_force_restart_overrides_stuck_load_operation(tmp_path: Path) -> None:
    """Forced restart kills a pre-bind stuck load process and keeps the aborted op state stable (AC-145)."""
    marker = f"vortex-v101-stuck-{uuid.uuid4().hex}"
    port = _free_port()
    sidecar_dir = tmp_path / "sidecars"
    never_ready = [sys.executable, "-c", "import time; time.sleep(60)", marker]
    restarts: list[int] = []
    try:
        app = build_app(
            catalog=Catalog(entries=[_entry(port, never_ready, public_id="stuck-m1")]),
            sidecar_dir=sidecar_dir,
            on_shutdown=lambda: None,
            on_restart=lambda: restarts.append(1),
        )
        client = TestClient(app)
        load = client.post("/api/models/stuck-m1/load")
        assert load.status_code == 202
        op = load.json()["operation"]
        assert client.get(f"/api/operations/{op}").json()["state"] == "loading"

        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and (
            not _find_marked(marker) or SidecarStore(sidecar_dir).read("stuck-m1") is None
        ):
            time.sleep(0.05)
        assert _find_marked(marker), "stuck pre-bind process must have spawned before force restart"

        refused = client.post("/api/restart")
        assert refused.status_code == 409
        assert refused.json()["detail"]["busy"] is True
        assert refused.json()["detail"]["operation"] == op
        assert restarts == []

        forced = client.post("/api/restart?force=true")
        assert forced.status_code == 200
        body = forced.json()
        assert body["restarting"] is True
        assert body["forced"] is True
        assert "stuck-m1" in body["unloaded"]
        assert restarts == [1], "forced restart must invoke restart hook once"

        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and _find_marked(marker):
            time.sleep(0.05)
        assert _find_marked(marker) == [], "forced restart must kill the pre-bind stuck process"
        assert SidecarStore(sidecar_dir).read("stuck-m1") is None

        # Wait for the background worker to observe child death and confirm it does not overwrite op state
        time.sleep(0.5)
        snap = client.get(f"/api/operations/{op}").json()
        assert snap["state"] == "error"
        assert snap["phase"] == "failed"
        assert snap["message"] == "aborted by forced restart"
    finally:
        _kill_marked(marker)


def test_force_restart_completes_when_prebind_process_ignores_sigterm(tmp_path: Path) -> None:
    """Forced restart completes, force-kills pre-bind SIGTERM-ignoring process, and preserves terminal state (AC-145)."""
    marker = f"vortex-v101-sigterm-ign-{uuid.uuid4().hex}"
    port = _free_port()
    sidecar_dir = tmp_path / "sidecars"
    cmd = [
        sys.executable,
        "-c",
        "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)",
        marker,
    ]
    restarts: list[int] = []
    try:
        app = build_app(
            catalog=Catalog(entries=[_entry(port, cmd, public_id="stuck-sigterm-ign")]),
            sidecar_dir=sidecar_dir,
            on_shutdown=lambda: None,
            on_restart=lambda: restarts.append(1),
        )
        client = TestClient(app)
        load = client.post("/api/models/stuck-sigterm-ign/load")
        assert load.status_code == 202
        op = load.json()["operation"]

        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and (
            not _find_marked(marker) or SidecarStore(sidecar_dir).read("stuck-sigterm-ign") is None
        ):
            time.sleep(0.05)
        assert _find_marked(marker), "pre-bind process must have spawned before force restart"
        time.sleep(0.3)

        forced = client.post("/api/restart?force=true")
        assert forced.status_code == 200
        body = forced.json()
        assert body["restarting"] is True
        assert body["forced"] is True
        assert "stuck-sigterm-ign" in body["unloaded"]
        assert restarts == [1], "forced restart must invoke restart hook once"

        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and _find_marked(marker):
            time.sleep(0.05)
        assert _find_marked(marker) == [], "SIGTERM-ignoring pre-bind process must be dead"
        assert SidecarStore(sidecar_dir).read("stuck-sigterm-ign") is None

        time.sleep(0.5)
        snap = client.get(f"/api/operations/{op}").json()
        assert snap["state"] == "error"
        assert snap["phase"] == "failed"
        assert snap["message"] == "aborted by forced restart"
    finally:
        _kill_marked(marker)


def test_force_restart_overrides_stuck_unload_and_preserves_terminal_state(
    tmp_path: Path, monkeypatch
) -> None:
    """Forced restart overrides a genuinely stuck unload and keeps the aborted op state stable (AC-145)."""
    port = _free_port()
    entry = _entry(
        port,
        [sys.executable, "-m", "tests.fake_server", str(port)],
        public_id="stuck-u1",
        runtime="fake",
    )
    gate = threading.Event()
    terminate_calls: list[str] = []
    orig_terminate = Lifecycle.terminate

    def blocked_first_terminate(self: Lifecycle, target: CatalogEntry) -> bool:
        terminate_calls.append(target.public_id)
        if len(terminate_calls) == 1:
            gate.wait(5.0)
            return True
        return orig_terminate(self, target)

    monkeypatch.setattr(Lifecycle, "terminate", blocked_first_terminate)
    restarts: list[int] = []
    try:
        app = build_app(
            catalog=Catalog(entries=[entry]),
            sidecar_dir=tmp_path / "sidecars",
            on_shutdown=lambda: None,
            on_restart=lambda: restarts.append(1),
        )
        client = TestClient(app)
        load_op = client.post("/api/models/stuck-u1/load").json()["operation"]
        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline and client.get(f"/api/operations/{load_op}").json()["state"] != "ready":
            time.sleep(0.05)
        assert client.get(f"/api/operations/{load_op}").json()["state"] == "ready"

        unload_op = client.post("/api/models/stuck-u1/unload").json()["operation"]
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and not terminate_calls:
            time.sleep(0.02)
        assert client.get(f"/api/operations/{unload_op}").json()["state"] == "unloading"

        refused = client.post("/api/restart")
        assert refused.status_code == 409
        assert refused.json()["detail"]["busy"] is True
        assert refused.json()["detail"]["operation"] == unload_op
        assert restarts == []

        forced = client.post("/api/restart?force=true")
        assert forced.status_code == 200
        body = forced.json()
        assert body["restarting"] is True
        assert body["forced"] is True
        assert "stuck-u1" in body["unloaded"]
        assert restarts == [1]

        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and _find_listening_pid(port) is not None:
            time.sleep(0.05)
        assert _find_listening_pid(port) is None, "forced restart must terminate the model process"

        gate.set()
        time.sleep(0.3)
        snap = client.get(f"/api/operations/{unload_op}").json()
        assert snap["state"] == "error"
        assert snap["phase"] == "failed"
        assert snap["message"] == "aborted by forced restart"
    finally:
        gate.set()
        pid = _find_listening_pid(port)
        if pid is not None:
            try:
                psutil.Process(pid).kill()
            except psutil.Error:
                pass


def test_force_restart_still_blocked_by_engine_update(tmp_path: Path) -> None:
    """An active engine binary update still blocks POST /api/restart?force=true (AC-145)."""
    gate = threading.Event()
    restarts: list[int] = []

    def versions(refresh: bool = True) -> list[EngineVersion]:
        return [EngineVersion("omlx", "0.8.7", "0.9.1", True)]

    def install(_version: EngineVersion) -> None:
        gate.wait(5)

    updates = EngineUpdates(lambda _e: [], versions, install, 0.01)
    app = build_app(
        catalog=Catalog(entries=[_entry(_free_port(), ["/usr/bin/false"], public_id="muse", runtime="omlx")]),
        sidecar_dir=tmp_path / "sidecars",
        engine_updates=updates,
        on_shutdown=lambda: None,
        on_restart=lambda: restarts.append(1),
    )
    client = TestClient(app)
    try:
        client.post("/api/engine-updates/scan")
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and client.get("/api/engine-updates").json()["activity"] != "":
            time.sleep(0.01)
        client.post("/api/engine-updates/run", json={"engines": ["omlx"]})
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            engines = client.get("/api/engine-updates").json()["engines"]
            if engines and engines[0]["status"] == "updating":
                break
            time.sleep(0.01)

        resp = client.post("/api/restart?force=true")
        assert resp.status_code == 409
        assert resp.json()["detail"] == {"message": "oMLX is being updated", "busy": True}
        assert restarts == []
    finally:
        gate.set()
