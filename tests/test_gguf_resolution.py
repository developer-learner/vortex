"""Frozen suite v57: Add resolves and verifies a GGUF file (AC-72, AC-73).

LM Studio can report a GGUF path without the folder it really sits in. The
fixture tests/fixtures/lms-ls-qwen4-ud.json is the real `lms ls --json` row
captured on 2026-12-13: LM Studio reports
`Qwen4-35B-A3B-GGUF/UD-Q8_K_XL/...` while the files are under
`unsloth/Qwen4-35B-A3B-GGUF/UD-Q8_K_XL/...`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry
from vortex.catalog_synth import SynthesisError, synthesize_entry
from vortex.discovery import DiscoveredModel, lmstudio_model_paths

TESTS_DIR = Path(__file__).parent
UD_ROW = json.loads((TESTS_DIR / "fixtures/lms-ls-qwen4-ud.json").read_text(encoding="utf-8"))
REPORTED = UD_ROW[0]["path"]
MISSING = "/nonexistent-vortex-test/pub/Missing-Q4_K_M.gguf"


def _gguf(key: str, path: str | None) -> DiscoveredModel:
    return DiscoveredModel(
        key=key, display_name=key, publisher="pub", architecture="qwen4exp",
        quantization="Q8_K_XL", size_bytes=62_290_657_568, max_context=1_048_576,
        fmt="gguf", source="lmstudio", path=path)


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return path


def _entry(public_id: str, port: int, launch: list[str]) -> CatalogEntry:
    return CatalogEntry.model_validate({
        "public_id": public_id, "runtime": "llama-server", "engine": "llama.cpp",
        "launch_command": launch, "port": port,
        "ready_url": f"http://127.0.0.1:{port}/v1/models",
        "chat_endpoint": f"http://127.0.0.1:{port}/v1/chat/completions",
    })


def test_reported_path_without_its_folder_resolves_to_the_real_shard(tmp_path: Path) -> None:
    """The captured listing resolves one folder deeper to the existing first shard (AC-72)."""
    reported = lmstudio_model_paths(run=lambda: json.dumps(UD_ROW), models_root=tmp_path)["ud"]
    assert reported == str(tmp_path / REPORTED)
    real = _touch(tmp_path / "unsloth" / REPORTED)
    entry = synthesize_entry(_gguf("ud", reported), Catalog(), models_root=tmp_path)
    cmd = entry.launch_command
    assert cmd[cmd.index("-m") + 1] == str(real)
    assert entry.source_path == str(real)


def test_an_existing_reported_file_is_used_as_is(tmp_path: Path) -> None:
    real = _touch(tmp_path / "pub" / "M" / "m-Q4_K_M.gguf")
    _touch(tmp_path / "other" / "pub" / "M" / "m-Q4_K_M.gguf")
    entry = synthesize_entry(_gguf("m", str(real)), Catalog(), models_root=tmp_path)
    assert entry.source_path == str(real)


def test_a_missing_gguf_is_refused(tmp_path: Path) -> None:
    """No file at the path or one folder deeper -> SynthesisError 'not found' (AC-73)."""
    with pytest.raises(SynthesisError, match="not found"):
        synthesize_entry(_gguf("ud", str(tmp_path / REPORTED)), Catalog(), models_root=tmp_path)


def test_an_ambiguous_gguf_is_refused(tmp_path: Path) -> None:
    """Two folders hold the same relative file -> SynthesisError 'ambiguous' (AC-73)."""
    _touch(tmp_path / "unsloth" / REPORTED)
    _touch(tmp_path / "lmstudio-community" / REPORTED)
    with pytest.raises(SynthesisError, match="ambiguous"):
        synthesize_entry(_gguf("ud", str(tmp_path / REPORTED)), Catalog(), models_root=tmp_path)


def test_a_resolved_file_already_served_is_refused(tmp_path: Path) -> None:
    """The 'already in the catalog' check uses the resolved file (AC-72)."""
    real = _touch(tmp_path / "unsloth" / REPORTED)
    served = Catalog(entries=[_entry("qwen4-hand", 8301, ["/x", "-m", str(real)])])
    with pytest.raises(SynthesisError, match="already"):
        synthesize_entry(_gguf("ud", str(tmp_path / REPORTED)), served, models_root=tmp_path)


def _client(tmp_path: Path) -> tuple[TestClient, Path]:
    local = tmp_path / "catalog.local.json"
    app = build_app(
        catalog=Catalog(entries=[]),
        sidecar_dir=tmp_path / "sidecars",
        model_discovery=lambda catalog_entries=None: [_gguf("missing-gguf", MISSING)],
        local_catalog_path=local,
        on_shutdown=lambda: None,
        on_restart=lambda: None,
    )
    return TestClient(app), local


def test_add_reports_a_missing_gguf_and_saves_nothing(tmp_path: Path) -> None:
    """Add answers 422 with the reason; the local file is not written (AC-73)."""
    client, local = _client(tmp_path)
    resp = client.post("/api/discovered-models/missing-gguf/add")
    assert resp.status_code == 422
    assert "not found" in json.dumps(resp.json()["detail"])
    assert not local.exists()
    assert client.get("/api/catalog").json()["entries"] == []


def test_add_all_new_skips_a_missing_gguf_with_its_reason(tmp_path: Path) -> None:
    """Add all new lists the model as skipped and adds nothing (AC-73)."""
    client, _ = _client(tmp_path)
    body = client.post("/api/discovered-models/add-new").json()
    assert body["added"] == []
    skipped = {s["key"]: s["reason"] for s in body["skipped"]}
    assert "not found" in skipped["missing-gguf"]
    assert client.get("/api/catalog").json()["entries"] == []
