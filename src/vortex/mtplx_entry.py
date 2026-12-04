"""Helpers for building MTPX catalog entries from discovered local models."""

from pathlib import Path

from .catalog import CatalogEntry
from .discovery import DiscoveredModel


def repo_id_for(path: str) -> str:
    """Derive an ``org/name`` repo id from a local model folder path.

    Uses the last folder name (ignoring one trailing ``/``) and replaces
    only its first ``--`` with ``/``.
    """
    folder = Path(path.rstrip("/")).name
    return folder.replace("--", "/", 1)


def mtplx_entry(
    model: DiscoveredModel,
    public_id: str,
    port: int,
    binary: str,
    quant: str | None,
) -> CatalogEntry:
    """Build a :class:`CatalogEntry` describing an MTPX runtime for ``model``."""
    repo_id = repo_id_for(model.path) if model.path else ""
    ram_estimate_gb: float | None = None
    if model.size_bytes:
        ram_estimate_gb = round(model.size_bytes / 1024**3, 1)
    exclusive = ram_estimate_gb is not None and ram_estimate_gb > 40
    return CatalogEntry.model_validate(
        {
            "public_id": public_id,
            "runtime": "mtplx",
            "engine": "mtplx",
            "launch_command": [
                binary,
                "quickstart",
                "--model",
                repo_id,
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--model-id",
                public_id,
            ],
            "port": port,
            "ready_url": f"http://127.0.0.1:{port}/v1/models",
            "chat_endpoint": f"http://127.0.0.1:{port}/v1/chat/completions",
            "upstream_alias": public_id,
            "source_path": model.path,
            "origin": "local",
            "display_name": model.display_name,
            "quant": quant,
            "extras": ["MTP"],
            "ram_estimate_gb": ram_estimate_gb,
            "exclusive": exclusive,
        }
    )