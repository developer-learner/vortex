"""Estimate the context window a model can use from local clues."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from .catalog import CatalogEntry
from .context_probe import clean_limit
from .gguf_context import gguf_context_length

logger = logging.getLogger(__name__)

_SIZE_FLAGS = (
    "--ctx-size",
    "-c",
    "--max-context",
    "--context-window",
    "--max-prompt-tokens",
)

_CONFIG_KEYS = (
    "max_position_embeddings",
    "model_max_length",
    "max_sequence_length",
    "seq_length",
    "context_length",
)


def _parse_size(text: str) -> int | None:
    match = re.fullmatch(r"(\d+)([kM])?", text, re.IGNORECASE)
    if not match:
        return None
    number = int(match.group(1))
    suffix = match.group(2)
    if suffix and suffix.upper() == "K":
        number *= 1024
    elif suffix and suffix.upper() == "M":
        number *= 1_000_000
    return number


def launch_limit(command: list[str]) -> int | None:
    """Return the context size written in *command*, or ``None``."""
    index = 0
    while index < len(command):
        token = command[index]
        for flag in _SIZE_FLAGS:
            if token == flag:
                if index + 1 >= len(command):
                    break
                result = clean_limit(_parse_size(command[index + 1]))
                if result is not None:
                    return result
                break
            prefix = flag + "="
            if token.startswith(prefix):
                result = clean_limit(_parse_size(token[len(prefix):]))
                if result is not None:
                    return result
                break
        index += 1
    return None


def _limit_from_gguf(path: str) -> int | None:
    try:
        return clean_limit(gguf_context_length(path))
    except (OSError, ValueError) as exc:
        logger.info("failed to read GGUF %s: %s", path, exc)
        return None


def _limit_from_config(config_path: Path) -> int | None:
    try:
        raw = config_path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, ValueError) as exc:
        logger.info("failed to read config %s: %s", config_path, exc)
        return None

    if not isinstance(data, dict):
        return None

    text_config = data.get("text_config")
    if isinstance(text_config, dict):
        for key in _CONFIG_KEYS:
            result = clean_limit(text_config.get(key))
            if result is not None:
                return result

    for key in _CONFIG_KEYS:
        result = clean_limit(data.get(key))
        if result is not None:
            return result

    return None


def _first_gguf_in_dir(directory: Path) -> str | None:
    try:
        entries = sorted(directory.iterdir())
    except OSError as exc:
        logger.info("failed to list directory %s: %s", directory, exc)
        return None

    for entry in entries:
        if (
            entry.is_file()
            and entry.suffix == ".gguf"
            and not entry.name.startswith("mmproj")
        ):
            return str(entry)
    return None


def _limit_from_path(path: str) -> int | None:
    p = Path(path)

    if p.suffix == ".gguf":
        return _limit_from_gguf(path)

    if p.is_dir():
        config_path = p / "config.json"
        if config_path.exists():
            return _limit_from_config(config_path)
        gguf_path = _first_gguf_in_dir(p)
        if gguf_path is not None:
            return _limit_from_gguf(gguf_path)

    return None


def _cached_folders(name: str) -> list[str]:
    folder = name.replace("/", "--")
    home = Path.home()
    result: list[str] = [str(home / ".mtplx" / "models" / folder)]
    hub_dir = home / ".cache" / "huggingface" / "hub" / ("models--" + folder)
    refs_main = hub_dir / "refs" / "main"
    try:
        version = refs_main.read_text(encoding="utf-8").strip()
    except (OSError, ValueError) as exc:
        logger.info("failed to read ref %s: %s", refs_main, exc)
        return result
    if version:
        result.append(str(hub_dir / "snapshots" / version))
    return result


def estimated_limit(entry: CatalogEntry) -> int | None:
    """Return the estimated context limit for *entry*, or ``None``."""
    result = launch_limit(entry.launch_command)
    if result is not None:
        return result

    paths_to_try: list[str] = []

    if entry.source_path:
        paths_to_try.append(entry.source_path)

    cmd = entry.launch_command
    for i, token in enumerate(cmd):
        if token in ("--model", "-m") and i + 1 < len(cmd):
            candidate = cmd[i + 1]
            if Path(candidate).is_absolute():
                paths_to_try.append(candidate)
                break

    model_dir: str | None = None
    for i, token in enumerate(cmd):
        if token == "--model-dir" and i + 1 < len(cmd):
            model_dir = cmd[i + 1]
            break

    if model_dir is not None:
        paths_to_try.append(model_dir)
        alias = entry.upstream_alias or entry.public_id
        paths_to_try.append(str(Path(model_dir) / alias))

    for path in paths_to_try:
        result = _limit_from_path(path)
        if result is not None:
            return result

    names: list[str] = []
    for i, token in enumerate(cmd):
        if token in ("--model", "-m") and i + 1 < len(cmd):
            candidate = cmd[i + 1]
            if not Path(candidate).is_absolute():
                names.append(candidate)
    alias = entry.upstream_alias or entry.public_id
    names.append(alias)

    for name in names:
        if name.startswith("/"):
            continue
        for folder in _cached_folders(name):
            result = _limit_from_path(str(folder))
            if result is not None:
                return result

    return None