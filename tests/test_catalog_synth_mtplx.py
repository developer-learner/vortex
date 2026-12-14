"""Frozen suite v49: MTPLX pack -> catalog entry (AC-57, AC-59).

An added pack is served by `mtplx quickstart` under its Hugging Face repo id,
answering as its own public id so Vortex's model remap reaches it.
"""

from __future__ import annotations

import pytest
from vortex.mtplx_entry import mtplx_entry, repo_id_for

from vortex.catalog import Catalog, CatalogEntry
from vortex.catalog_synth import RUNTIME_BINARIES, SynthesisError, synthesize_entry
from vortex.discovery import DiscoveredModel

PACK = "/Users/me/.mtplx/models/Youssofal--Inkling-2-Mini-MTPLX-Optimized-Quality"
PID = "youssofal--inkling-2-mini-mtplx-optimized-quality"
REPO = "Youssofal/Inkling-2-Mini-MTPLX-Optimized-Quality"


def _model(**overrides: object) -> DiscoveredModel:
    base: dict[str, object] = {
        "key": PID, "display_name": "Inkling-2-Mini-MTPLX-Optimized-Quality",
        "publisher": "Youssofal", "architecture": "inkling2_loop",
        "size_bytes": 20 * 2**30, "fmt": "mtplx", "source": "mtplx", "path": PACK,
    }
    base.update(overrides)
    return DiscoveredModel(**base)  # type: ignore[arg-type]


def _entry(public_id: str, port: int, **overrides: object) -> CatalogEntry:
    base: dict[str, object] = {
        "public_id": public_id, "runtime": "omlx", "engine": "omlx",
        "launch_command": ["/bin/true"], "port": port,
        "ready_url": f"http://127.0.0.1:{port}/v1/models",
        "chat_endpoint": f"http://127.0.0.1:{port}/v1/chat/completions",
    }
    base.update(overrides)
    return CatalogEntry.model_validate(base)


def test_repo_id_is_the_folder_name_with_the_first_separator_as_a_slash() -> None:
    assert repo_id_for(PACK) == REPO
    assert repo_id_for(PACK + "/") == REPO
    assert repo_id_for("/m/Org--name--v2") == "Org/name--v2"


def test_mtplx_pack_becomes_an_mtplx_quickstart_entry() -> None:
    """mtplx quickstart --model <repo id> ... --model-id <public id> (AC-57)."""
    entry = synthesize_entry(_model(), Catalog(entries=[_entry("hand", 8200)]))
    assert entry.runtime == "mtplx"
    assert entry.engine == "mtplx"
    assert entry.public_id == PID
    assert entry.port == 8201
    assert entry.launch_command == [
        RUNTIME_BINARIES["mtplx"], "quickstart", "--model", REPO,
        "--host", "127.0.0.1", "--port", "8201", "--model-id", PID]
    assert entry.ready_url == "http://127.0.0.1:8201/v1/models"
    assert entry.chat_endpoint == "http://127.0.0.1:8201/v1/chat/completions"
    assert entry.upstream_alias == PID
    assert entry.source_path == PACK
    assert entry.origin == "local"
    assert entry.display_name == "Inkling-2-Mini-MTPLX-Optimized-Quality"
    assert entry.extras == ["MTP"]
    assert entry.ram_estimate_gb == 20.0
    assert entry.exclusive is False


def test_mtplx_entry_is_exclusive_above_40_gib() -> None:
    entry = synthesize_entry(_model(size_bytes=45 * 2**30), Catalog())
    assert entry.ram_estimate_gb == 45.0
    assert entry.exclusive is True


def test_mtplx_entry_builder_uses_the_given_binary_and_quant() -> None:
    entry = mtplx_entry(_model(), PID, 8250, "/x/bin/mtplx", "4-bit")
    assert entry.launch_command[0] == "/x/bin/mtplx"
    assert entry.launch_command[entry.launch_command.index("--port") + 1] == "8250"
    assert entry.quant == "4-bit"
    assert entry.port == 8250


def test_pack_already_launched_by_repo_id_is_refused() -> None:
    """A config entry that starts the pack by repo id already serves it (AC-59)."""
    served = _entry("mtplx-inkling", 8001, launch_command=[
        "/opt/homebrew/bin/mtplx", "quickstart", "--model", REPO, "--port", "8001"])
    with pytest.raises(SynthesisError, match="already"):
        synthesize_entry(_model(), Catalog(entries=[served]))


def test_pack_already_served_from_its_folder_is_refused() -> None:
    with pytest.raises(SynthesisError, match="already"):
        synthesize_entry(_model(), Catalog(entries=[_entry("h", 8001, source_path=PACK)]))


def test_pack_without_an_architecture_is_refused() -> None:
    with pytest.raises(SynthesisError, match="architecture"):
        synthesize_entry(_model(architecture=None), Catalog())
