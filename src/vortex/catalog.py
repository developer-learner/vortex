"""Catalog model definition.

The catalog is config-first: only configured entries are loadable. Scanning is
never used to make a model loadable — it can only report "discovered, not
configured".

Terms (see docs/GLOSSARY.md):
- public model id: what clients call it (stable, e.g. Flash_IQ3XXS)
- runtime: the loader app (mtplx, omlx, vmlx, llama-server, LM Studio, ds4)
- engine: the compute core the runtime uses (llama.cpp, MLX, ...)
- upstream alias: what the runtime itself calls the model
"""

from __future__ import annotations

import json
import logging
import os

log = logging.getLogger(__name__)
_log = log
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

MODEL_STATES = Literal["unloaded", "loading", "ready", "unloading", "error"]


class CatalogEntry(BaseModel):
    """One loadable model."""

    public_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    runtime: str
    engine: str
    launch_command: list[str]
    port: int = Field(ge=1, le=65535)
    ready_url: str
    chat_endpoint: str
    upstream_alias: str | None = None
    ram_estimate_gb: float | None = None
    ctx_size: int | None = None
    exclusive: bool = True
    pinned: bool = False
    source_path: str | None = None
    origin: Literal["config", "local"] = "config"
    # Display-only: the menu shows name · quant · runtime · extras. Clients
    # keep addressing the model by public_id.
    display_name: str | None = None
    quant: str | None = None
    extras: list[str] = Field(default_factory=list)
    # Display-only override; otherwise derived from the model path or alias.
    publisher: str | None = None

    @field_validator("launch_command")
    @classmethod
    def _nonempty_command(cls, v: list[str]) -> list[str]:
        if not v or not v[0]:
            raise ValueError("launch_command must be a non-empty argv")
        return v

    @field_validator("ready_url", "chat_endpoint")
    @classmethod
    def _valid_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        from urllib.parse import urlparse

        if not urlparse(v).netloc:
            raise ValueError("URL missing host")
        return v

    @field_validator("ram_estimate_gb")
    @classmethod
    def _positive_ram(cls, v: float | None) -> float | None:
        if v is not None and v <= 0:
            raise ValueError("ram_estimate_gb must be > 0")
        return v

    @field_validator("ctx_size")
    @classmethod
    def _positive_ctx(cls, v: int | None) -> int | None:
        if v is not None and v <= 0:
            raise ValueError("ctx_size must be > 0")
        return v


class RejectedEntry(BaseModel):
    """A local entry that could not be loaded."""

    public_id: str | None = None
    reason: str
    raw: object = None


class Catalog(BaseModel):
    """The full set of loadable models (config-first)."""

    entries: list[CatalogEntry] = Field(default_factory=list)
    rejected: list[RejectedEntry] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_uniqueness(self) -> Catalog:
        """Duplicate ids/ports are rejected on ANY construction path — direct
        construction, model_validate, or load_catalog — not just by a post-hoc
        assert the caller must remember to run."""
        seen_ids: dict[str, str] = {}
        seen_ports: dict[int, str] = {}
        for e in self.entries:
            if e.public_id in seen_ids:
                raise ValueError(
                    f"duplicate public id {e.public_id!r} "
                    f"(seen in {seen_ids[e.public_id]} and {e.runtime})"
                )
            seen_ids[e.public_id] = e.runtime
            if e.port in seen_ports:
                raise ValueError(f"duplicate port {e.port} ({seen_ports[e.port]} and {e.public_id})")
            seen_ports[e.port] = e.public_id
        return self

    def by_public_id(self, public_id: str) -> CatalogEntry | None:
        for e in self.entries:
            if e.public_id == public_id:
                return e
        return None

    def assert_unique_public_ids(self) -> None:
        seen: dict[str, str] = {}
        for e in self.entries:
            if e.public_id in seen:
                raise ValueError(
                    f"duplicate public id {e.public_id!r} (seen in {seen[e.public_id]} and {e.runtime})"
                )
            seen[e.public_id] = e.runtime

    def assert_unique_ports(self) -> None:
        seen: dict[int, str] = {}
        for e in self.entries:
            if e.port in seen:
                raise ValueError(
                    f"duplicate port {e.port} ({seen[e.port]} and {e.public_id})"
                )
            seen[e.port] = e.public_id

    def add(self, entry: CatalogEntry) -> None:
        """Add an entry in-place. Raises ValueError on duplicate public id or port."""
        for e in self.entries:
            if e.public_id == entry.public_id:
                raise ValueError(
                    f"duplicate public id {entry.public_id!r} "
                    f"(seen in {e.runtime} and {entry.runtime})"
                )
            if e.port == entry.port:
                raise ValueError(f"duplicate port {entry.port} ({e.public_id} and {entry.public_id})")
        self.entries.append(entry)

    def remove(self, public_id: str) -> CatalogEntry:
        """Remove an entry by public_id in-place. Returns the removed entry."""
        for i, e in enumerate(self.entries):
            if e.public_id == public_id:
                if e.origin == "config":
                    raise ValueError(f"cannot remove config entry {public_id!r}")
                return self.entries.pop(i)
        raise KeyError(public_id)


def load_catalog(path: Path, local_path: Path | None = None) -> Catalog:
    """Load and validate a catalog file. Raises ValueError on any problem."""
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    try:
        config_catalog = Catalog.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"catalog {path} invalid: {exc}") from exc
    config_entries = list(config_catalog.entries)
    rejected: list[RejectedEntry] = []
    accepted_local: list[CatalogEntry] = []
    taken_ids: dict[str, str] = {e.public_id: e.runtime for e in config_entries}
    taken_ports: dict[int, str] = {e.port: e.public_id for e in config_entries}
    if local_path is not None and local_path.exists():
        try:
            local_raw = json.loads(local_path.read_text(encoding="utf-8"))
        except ValueError as exc:
            unreadable_name = local_path.name + ".unreadable"
            os.replace(local_path, local_path.with_name(unreadable_name))
            rejected.append(RejectedEntry(
                public_id=None,
                reason="local catalog unreadable: " + str(exc) + "; moved to " + unreadable_name,
                raw=None,
            ))
            log.warning("local catalog unreadable: %s; moved to %s", exc, unreadable_name)
        else:
            if not isinstance(local_raw, dict) or not isinstance(local_raw.get("entries"), list):
                unreadable_name = local_path.name + ".unreadable"
                os.replace(local_path, local_path.with_name(unreadable_name))
                detail = "expected dict with 'entries' list"
                rejected.append(RejectedEntry(
                    public_id=None,
                    reason="local catalog unreadable: " + detail + "; moved to " + unreadable_name,
                    raw=None,
                ))
                log.warning("local catalog unreadable: %s; moved to %s", detail, unreadable_name)
            else:
                for row in local_raw["entries"]:
                    pid: str | None = None
                    if isinstance(row, dict):
                        pid_val = row.get("public_id")
                        if isinstance(pid_val, str):
                            pid = pid_val
                    if not isinstance(row, dict):
                        rej = RejectedEntry(public_id=None, reason="invalid entry: expected dict", raw=row)
                        rejected.append(rej)
                        log.warning("rejected local entry: %s", rej.reason)
                        continue
                    try:
                        entry = CatalogEntry.model_validate({**row, "origin": "local"})
                    except ValidationError as exc:
                        first_msg = exc.errors()[0]["msg"]
                        rej = RejectedEntry(public_id=pid, reason="invalid entry: " + first_msg, raw=row)
                        rejected.append(rej)
                        log.warning("rejected local entry: %s", rej.reason)
                        continue
                    if entry.public_id in taken_ids:
                        rej = RejectedEntry(
                            public_id=entry.public_id,
                            reason="duplicate public id " + entry.public_id,
                            raw=row,
                        )
                        rejected.append(rej)
                        log.warning("rejected local entry: %s", rej.reason)
                        continue
                    if entry.port in taken_ports:
                        other_id = taken_ports[entry.port]
                        rej = RejectedEntry(
                            public_id=entry.public_id,
                            reason="duplicate port " + str(entry.port) + " (used by " + other_id + ")",
                            raw=row,
                        )
                        rejected.append(rej)
                        log.warning("rejected local entry: %s", rej.reason)
                        continue
                    accepted_local.append(entry)
                    taken_ids[entry.public_id] = entry.runtime
                    taken_ports[entry.port] = entry.public_id
    catalog = Catalog(entries=config_entries + accepted_local, rejected=rejected)
    catalog.assert_unique_public_ids()
    catalog.assert_unique_ports()
    return catalog


def save_local_entries(catalog: Catalog, local_path: Path) -> None:
    """Persist only origin='local' entries to local_path atomically."""
    local_entries = [
        e.model_dump(mode="json") for e in catalog.entries if e.origin == "local"
    ]
    rejected_rows: list[dict[str, object]] = []
    for rej in catalog.rejected:
        if rej.raw is not None:
            rejected_rows.append(rej.raw)
    data: dict[str, object] = {"entries": local_entries}
    if rejected_rows:
        data["rejected"] = rejected_rows
    tmp_path = local_path.with_suffix(local_path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp_path, local_path)
