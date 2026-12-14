"""Frozen suite v49: MTPLX model packs on disk (AC-53, AC-54, AC-58).

A pack folder is laid out as in the frozen capture `captures/mtplx-packs.txt`:
<models root>/<Owner>--<Name>/ holding config.json, *.safetensors and
mtplx_runtime.json, among other files and sub-folders. Every test builds its
packs under tmp_path; no real ~/.mtplx is read.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import vortex.mtplx_packs as packs
from vortex.mtplx_packs import MTPLX_MODELS_ROOT, discover_all_models, mtplx_rows

from vortex.catalog import CatalogEntry

INKLING = "Youssofal--Inkling-2-Mini-MTPLX-Optimized-Quality"
QWEN = "Youssofal--Qwen3.8-27B-MTPLX-Optimized-Quality"


def _pack(root: Path, name: str, model_type: str = "inkling2_loop") -> Path:
    """A complete pack: config.json, a safetensors shard, the runtime contract."""
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "config.json").write_text(json.dumps({"model_type": model_type}))
    (folder / "model-00001-of-00001.safetensors").write_bytes(b"w" * 1000)
    (folder / "mtplx_runtime.json").write_text("{}")
    return folder


def test_models_root_is_the_mtplx_cache() -> None:
    assert MTPLX_MODELS_ROOT == Path.home() / ".mtplx/models"


def test_a_pack_folder_becomes_a_row(tmp_path: Path) -> None:
    """Owner--Name folder -> key, name, publisher, repo id, architecture (AC-53)."""
    folder = _pack(tmp_path, INKLING)
    rows = mtplx_rows(tmp_path)
    assert len(rows) == 1
    row = rows[0]
    assert row["key"] == "youssofal--inkling-2-mini-mtplx-optimized-quality"
    assert row["display_name"] == "Inkling-2-Mini-MTPLX-Optimized-Quality"
    assert row["publisher"] == "Youssofal"
    assert row["repo_id"] == "Youssofal/Inkling-2-Mini-MTPLX-Optimized-Quality"
    assert row["architecture"] == "inkling2_loop"
    assert row["path"] == str(folder)


def test_pack_size_counts_every_file_including_sub_folders(tmp_path: Path) -> None:
    """The real Inkling pack keeps its tokenizer in tiktoken/ (capture)."""
    folder = _pack(tmp_path, INKLING)
    (folder / "tiktoken").mkdir()
    (folder / "tiktoken" / "tokenizer.model").write_bytes(b"t" * 5000)
    expected = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
    assert expected > 6000
    assert mtplx_rows(tmp_path)[0]["size_bytes"] == expected


def test_rows_are_sorted_by_folder_name(tmp_path: Path) -> None:
    _pack(tmp_path, QWEN, "qwen3_5")
    _pack(tmp_path, INKLING)
    assert [r["repo_id"] for r in mtplx_rows(tmp_path)] == [
        "Youssofal/Inkling-2-Mini-MTPLX-Optimized-Quality",
        "Youssofal/Qwen3.8-27B-MTPLX-Optimized-Quality",
    ]


def test_folders_that_are_not_complete_packs_are_skipped(tmp_path: Path) -> None:
    """A partial download, a folder without the runtime contract or weights,
    and a folder not named Owner--Name are not packs (AC-54)."""
    _pack(tmp_path, INKLING)
    downloading = _pack(tmp_path, "Youssofal--Downloading")
    (downloading / "model-00001-of-00001.safetensors").rename(
        downloading / "model-00001-of-00001.safetensors.incomplete")
    (downloading / "mtp.safetensors").write_bytes(b"m")
    no_contract = _pack(tmp_path, "Youssofal--No-Contract")
    (no_contract / "mtplx_runtime.json").unlink()
    no_weights = _pack(tmp_path, "Youssofal--No-Weights")
    (no_weights / "model-00001-of-00001.safetensors").unlink()
    no_config = _pack(tmp_path, "Youssofal--No-Config")
    (no_config / "config.json").unlink()
    _pack(tmp_path, "not-an-owner-name-folder")
    (tmp_path / "stray-file.txt").write_text("x")
    assert [r["key"] for r in mtplx_rows(tmp_path)] == [INKLING.lower()]


def test_unreadable_config_lists_the_pack_without_an_architecture(tmp_path: Path) -> None:
    folder = _pack(tmp_path, INKLING)
    (folder / "config.json").write_text("{not json")
    assert mtplx_rows(tmp_path)[0]["architecture"] is None


def test_missing_models_root_yields_no_rows(tmp_path: Path) -> None:
    """No MTPLX cache is not an error: discovery simply finds no packs (AC-58)."""
    assert mtplx_rows(tmp_path / "absent") == []


def test_default_root_is_read_when_the_scan_runs(tmp_path: Path,
                                                monkeypatch: pytest.MonkeyPatch) -> None:
    _pack(tmp_path, INKLING)
    monkeypatch.setattr(packs, "MTPLX_MODELS_ROOT", tmp_path)
    assert [r["key"] for r in mtplx_rows()] == [INKLING.lower()]


def test_discover_all_models_adds_the_pack_scan_to_discovery(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """The dashboard's discovery is LM Studio discovery plus the pack scan."""
    calls: list[dict[str, object]] = []

    def fake_discover_models(**kwargs: object) -> list[object]:
        calls.append(kwargs)
        return []

    monkeypatch.setattr(packs, "discover_models", fake_discover_models)
    entry = CatalogEntry.model_validate({
        "public_id": "x", "runtime": "mtplx", "engine": "mtplx",
        "launch_command": ["/bin/true"], "port": 8001,
        "ready_url": "http://127.0.0.1:8001/v1/models",
        "chat_endpoint": "http://127.0.0.1:8001/v1/chat/completions"})
    assert discover_all_models(catalog_entries=[entry]) == []
    assert calls == [{"catalog_entries": [entry], "mtplx": mtplx_rows}]
