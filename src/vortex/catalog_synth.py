"""Discovered model -> catalog entry (the operator's Add click)."""
from __future__ import annotations

import os
import re
from pathlib import Path

from .catalog import Catalog, CatalogEntry
from .discovery import LMSTUDIO_MODELS_ROOT, DiscoveredModel
from .gguf_launch import gguf_launch_command, llama_server_binary
from .labels import describe
from .mtplx_entry import mtplx_entry, repo_id_for

PORT_RANGE = range(8200, 8300)
RUNTIME_BINARIES = {"mlx": "/opt/homebrew/bin/mlx-serve",
                    "gguf": "/opt/homebrew/bin/llama-server",
                    "mtplx": "/opt/homebrew/bin/mtplx"}


class SynthesisError(ValueError):
    """A discovered model that cannot become a catalog entry."""


def _resolve_gguf(reported: str, models_root: Path) -> str:
    p = Path(reported)
    if p.is_file():
        return reported
    if p.is_relative_to(models_root):
        rel = p.relative_to(models_root)
        matches = sorted(mp for mp in models_root.glob("*/" + str(rel)) if mp.is_file())
        if len(matches) == 1:
            return str(matches[0])
        if len(matches) > 1:
            raise SynthesisError(
                "ambiguous model file " + str(rel) + ": " + str(len(matches)) + " folders hold it"
            )
    raise SynthesisError("model file not found: " + reported)


def synthesize_entry(model: DiscoveredModel, catalog: Catalog,
                     binaries: dict[str, str] | None = None,
                     *,
                     models_root: Path = LMSTUDIO_MODELS_ROOT) -> CatalogEntry:
    if binaries is None:
        binaries = {**RUNTIME_BINARIES, "gguf": llama_server_binary()}
    path, fmt = model.path, model.fmt
    if path is None:
        raise SynthesisError(f"no local path known for {model.key}")
    if fmt not in binaries:
        raise SynthesisError(f"unsupported format {fmt}")
    if model.architecture is None:
        raise SynthesisError("no architecture reported (not a chat model)")
    if fmt == "gguf":
        path = _resolve_gguf(path, models_root)
    pid = re.sub(r"[^a-z0-9._-]", "-", model.key.lower())
    # CatalogEntry.public_id must start with a letter or digit. A key that
    # sanitizes to a leading symbol ("../foo", "__nl__") would otherwise raise
    # a pydantic ValidationError past the SynthesisError handler and surface as
    # a 500; it is a refusal with a reason, like every other synthesis failure
    # (AC-32), so name it here instead.
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", pid):
        raise SynthesisError(
            f"key {model.key} does not yield a usable model id "
            "(must start with a letter or digit)"
        )
    for e in catalog.entries:
        if fmt == "mtplx":
            if (e.public_id == pid or e.source_path == path
                    or path in e.launch_command
                    or repo_id_for(path) in e.launch_command):
                raise SynthesisError(f"already in the catalog as {e.public_id}")
        else:
            if e.public_id == pid or e.source_path == path or path in e.launch_command:
                raise SynthesisError(f"already in the catalog as {e.public_id}")
    free = [p for p in PORT_RANGE if p not in {e.port for e in catalog.entries}]
    if not free:
        raise SynthesisError("no free port in 8200-8299")
    port = free[0]
    if fmt == "mtplx":
        return mtplx_entry(model, pid, port, binaries[fmt], model.quantization)
    net = ["--host", "127.0.0.1", "--port", str(port)]
    labels = describe(path, fmt, model.quantization, model.architecture)
    if fmt == "mlx":
        rt, eng, cmd = "mlx-serve", "mlx-serve", [binaries[fmt], "--model", path, "--serve"]
        if labels.has_mtp:
            # mlx-serve only auto-enables MTP on dense models; force it for MoE too.
            net = [*net, "--mtp"]
    else:
        alias = os.path.basename(path.rstrip("/"))
        rt, eng = "llama-server", "llama.cpp"
        cmd = gguf_launch_command(
            binaries["gguf"],
            path,
            port,
            alias=alias,
            architecture=model.architecture,
            max_context=model.max_context,
        )
        net = []
    # Plain GiB (size / 1024^3), the unit the catalog and Activity Monitor
    # use (CEO 2026-10-11); the old size+10%-in-decimal-GB estimate mixed
    # units with the admission budget. Exclusive above 40 GiB, as before.
    ram = round(model.size_bytes / 2**30, 1) if model.size_bytes else None
    base = f"http://127.0.0.1:{port}/v1"
    return CatalogEntry.model_validate({
        "public_id": pid, "runtime": rt, "engine": eng,
        "launch_command": cmd + net, "port": port,
        "ready_url": f"{base}/models", "chat_endpoint": f"{base}/chat/completions",
        "upstream_alias": os.path.basename(path.rstrip("/")),
        "ram_estimate_gb": ram, "exclusive": ram is not None and ram > 40,
        "source_path": path, "origin": "local",
        "display_name": labels.display_name, "quant": labels.quant,
        "extras": labels.extras})