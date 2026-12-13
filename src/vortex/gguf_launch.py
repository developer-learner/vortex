"""Launch helpers for GGUF-based llama-server processes."""

import json
import logging
from pathlib import Path

log = logging.getLogger(__name__)

DEFAULT_LLAMA_SERVER = "/opt/homebrew/bin/llama-server"
RUNTIMES_FILE = Path(__file__).resolve().parents[2] / "config" / "runtimes.local.json"
MTP_ARCHITECTURES = frozenset({"qwen4exp"})
MAX_CONTEXT = 131072

__all__ = ["DEFAULT_LLAMA_SERVER", "find_mmproj", "gguf_launch_command", "llama_server_binary"]


def llama_server_binary(path: Path = RUNTIMES_FILE) -> str:
    """Resolve the llama-server binary path from a runtimes config file."""
    if not path.exists():
        return DEFAULT_LLAMA_SERVER

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        log.warning("Failed to read runtimes file: %s", exc)
        return DEFAULT_LLAMA_SERVER

    if isinstance(data, dict):
        value = data.get("llama-server")
        if isinstance(value, str) and Path(value).is_absolute():
            return value

    log.warning(
        "Runtimes file did not contain an absolute llama-server path: %s", path
    )
    return DEFAULT_LLAMA_SERVER


def find_mmproj(model_file: str) -> str | None:
    """Find a multimodal projector GGUF near the model file."""
    base = Path(model_file).parent
    candidates: list[Path] = []

    for directory in (base, base.parent):
        for match in directory.glob("mmproj*.gguf"):
            if match.is_file():
                candidates.append(match)

    if len(candidates) == 1:
        return str(candidates[0])
    return None


def gguf_launch_command(
    binary: str,
    model_file: str,
    port: int,
    *,
    alias: str,
    architecture: str | None,
    max_context: int | None,
) -> list[str]:
    """Build a synchronous llama-server command line for a GGUF model."""
    cmd: list[str] = [
        binary,
        "-m",
        model_file,
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--alias",
        alias,
        "--jinja",
        "-ngl",
        "99",
    ]

    if max_context:
        cmd.extend(["-c", str(min(max_context, MAX_CONTEXT))])

    mmproj = find_mmproj(model_file)
    if mmproj is not None:
        cmd.extend(["--mmproj", mmproj])

    if architecture in MTP_ARCHITECTURES:
        cmd.extend(["--spec-type", "draft-mtp", "--spec-draft-n-max", "2"])

    return cmd