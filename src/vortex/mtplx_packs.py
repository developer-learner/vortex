"""MTPLX pack discovery: enumerate complete local model packs and merge them into catalog discovery."""

from __future__ import annotations

import json
from pathlib import Path

from .catalog import CatalogEntry
from .discovery import DiscoveredModel, discover_models
from .mtplx_entry import repo_id_for

MTPLX_MODELS_ROOT = Path.home() / ".mtplx/models"

_REQUIRED_FILES = ("config.json", "mtplx_runtime.json")


def _is_complete_pack(folder: Path) -> bool:
    """Return True when *folder* holds a complete MTPLX pack."""
    if "--" not in folder.name:
        return False
    try:
        own_files = [p.name for p in folder.iterdir() if p.is_file()]
    except OSError:
        return False
    if any(name.endswith(".incomplete") for name in own_files):
        return False
    if not any(name.endswith(".safetensors") for name in own_files):
        return False
    return all(required in own_files for required in _REQUIRED_FILES)


def _read_architecture(config_path: Path) -> str | None:
    """Return the ``model_type`` from *config_path*, or None when it is not a valid JSON object."""
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    model_type = data.get("model_type")
    return model_type if isinstance(model_type, str) else None


def _sum_tree_size(folder: Path) -> int:
    """Return the summed size in bytes of every file in *folder* and its sub-folders."""
    total = 0
    for path in folder.rglob("*"):
        if path.is_file():
            total += path.stat().st_size
    return total


def _build_row(folder: Path) -> dict:
    """Build the public row dict for a complete pack *folder*."""
    publisher, display_name = folder.name.split("--", 1)
    return {
        "key": folder.name.lower(),
        "publisher": publisher,
        "display_name": display_name,
        "repo_id": repo_id_for(str(folder)),
        "path": str(folder),
        "size_bytes": _sum_tree_size(folder),
        "architecture": _read_architecture(folder / "config.json"),
    }


def mtplx_rows(models_root: Path | None = None) -> list[dict]:
    """Scan *models_root* (or ``MTPLX_MODELS_ROOT``) and return one row per complete pack."""
    root = models_root if models_root is not None else MTPLX_MODELS_ROOT
    try:
        entries = sorted(root.iterdir(), key=lambda p: p.name)
    except OSError:
        return []
    rows: list[dict] = []
    for entry in entries:
        if not entry.is_dir():
            continue
        if not _is_complete_pack(entry):
            continue
        try:
            rows.append(_build_row(entry))
        except OSError:
            # A folder that cannot be read is skipped per the brief.
            continue
    return rows


def discover_all_models(catalog_entries: list[CatalogEntry] | None = None) -> list[DiscoveredModel]:
    """Merge MTPLX packs into catalog discovery by delegating to ``discover_models``."""
    return discover_models(catalog_entries=catalog_entries, mtplx=mtplx_rows)