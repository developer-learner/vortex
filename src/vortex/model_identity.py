"""Deterministic model identity computation.

Computes a stable SHA-256 digest for catalog entries that is insensitive to
display labels and port numbers but sensitive to weight paths, quantisation,
engine, runtime, upstream alias, and launch command structure.
"""

import hashlib
import json
import logging
from .catalog import CatalogEntry

logger = logging.getLogger(__name__)


class ModelIdentityError(Exception):
    """Raised when model identity cannot be computed."""


def describe_model(entry: CatalogEntry) -> dict[str, object]:
    """Return a deterministic descriptor dict for *entry*.

    Fields returned:
        identity      – lowercase hex SHA-256 of the canonical identity payload
        display_name  – human-readable label, falling back to *public_id*
        quant         – quantisation string or ``None``
        engine        – inference engine identifier
        runtime       – runtime identifier

    The identity digest is computed from **public_id**, **engine**, **runtime**,
    **quant**, **source_path**, **upstream_alias** and **launch_command** using
    compact sorted UTF-8 JSON.  Port values inside *launch_command* are stripped
    so that changing only the listening port preserves the digest, while any
    change to a weight path or quantisation produces a new one.
    """
    try:
        identity_digest = _compute_identity(
            public_id=entry.public_id,
            engine=entry.engine,
            runtime=entry.runtime,
            quant=entry.quant,
            source_path=entry.source_path or "",
            upstream_alias=entry.upstream_alias or "",
            launch_command=list(entry.launch_command),
        )
    except Exception as exc:
        logger.error("Failed to compute model identity for %s", entry.public_id)
        raise ModelIdentityError(
            f"Cannot compute identity for {entry.public_id}"
        ) from exc

    return {
        "identity": identity_digest,
        "display_name": entry.display_name if entry.display_name else entry.public_id,
        "quant": entry.quant,
        "engine": entry.engine,
        "runtime": entry.runtime,
    }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _compute_identity(
    *,
    public_id: str,
    engine: str,
    runtime: str,
    quant: str | None,
    source_path: str,
    upstream_alias: str,
    launch_command: list[str],
) -> str:
    """Build the canonical payload and return its SHA-256 hex digest."""
    payload: dict[str, object] = {
        "public_id": public_id,
        "engine": engine,
        "runtime": runtime,
        "quant": quant,
        "source_path": source_path,
        "upstream_alias": upstream_alias,
        "launch_command": _strip_port(launch_command),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    logger.debug("Computed identity %s for public_id=%s", digest, public_id)
    return digest


def _strip_port(args: list[str]) -> list[str]:
    """Remove port values from an ordered argument list.

    Handles two forms:
        ``--port <value>``   → both tokens removed
        ``--port=<value>``   → entire token removed

    All other arguments (including their order) are preserved verbatim so that
    the digest remains stable across port changes.
    """
    result: list[str] = []
    skip_next = False
    for i, arg in enumerate(args):
        if skip_next:
            skip_next = False
            continue
        if arg == "--port":
            # --port followed by a value — drop both
            if i + 1 < len(args):
                skip_next = True
            continue
        if arg.startswith("--port="):
            # --port=value form — drop this single token
            continue
        result.append(arg)
    return result


