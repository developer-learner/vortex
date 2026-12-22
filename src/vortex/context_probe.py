"""Probe upstream servers for the context window they report."""

from __future__ import annotations

import logging

import httpx

from .catalog import CatalogEntry

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS: float = 2.0

_ENGINE_PROBE_PAGES: dict[
    str, tuple[str, tuple[tuple[tuple[str, ...], tuple[str, ...]], ...]]
] = {
    "llama.cpp": (
        "/props",
        ((("default_generation_settings",), ("n_ctx",)),),
    ),
    "mlx-dspark": (
        "/health",
        (((), ("context_window",)),),
    ),
}


def clean_limit(value: object) -> int | None:
    """Return *value* when it is a usable context-limit integer, else ``None``."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and 1 <= value <= 100_000_000:
        return value
    return None


def _fetch_json(url: str) -> object | None:
    """GET *url* and return the parsed JSON body, or ``None`` on any failure."""
    try:
        response = httpx.get(url, timeout=_TIMEOUT_SECONDS)
    except (httpx.HTTPError, ValueError) as exc:
        logger.info("request to %s failed: %s", url, exc)
        return None

    if response.status_code != 200:
        logger.info(
            "unexpected status %d from %s", response.status_code, url
        )
        return None

    try:
        result: object = response.json()
    except ValueError as exc:
        logger.info("invalid JSON from %s: %s", url, exc)
        return None

    return result


def _limit_from_keys(source: dict[object, object], keys: tuple[str, ...]) -> int | None:
    """Try each key in *keys* against *source*, returning the first accepted limit."""
    for key in keys:
        raw: object = source.get(key)
        cleaned = clean_limit(raw)
        if cleaned is not None:
            return cleaned
    return None


def _limit_from_nested(
    source: dict[object, object],
    container_keys: tuple[str, ...],
    leaf_keys: tuple[str, ...],
) -> int | None:
    """Try each leaf key inside the nested container named by *container_keys*."""
    current: object = source
    for ck in container_keys:
        if not isinstance(current, dict):
            return None
        current = current.get(ck)
    if not isinstance(current, dict):
        return None
    return _limit_from_keys(current, leaf_keys)


def reported_limit(entry: CatalogEntry) -> int | None:
    """Return the context limit the entry's own server reports, or ``None``.

    Never raises.
    """
    root: str = entry.chat_endpoint
    root = root.removesuffix("/v1/chat/completions")

    alias: str = entry.upstream_alias or entry.public_id

    # --- Step 1: GET <root>/v1/models ----------------------------------------
    models_url: str = f"{root}/v1/models"
    data = _fetch_json(models_url)

    if isinstance(data, dict):
        model_list_obj: object = data.get("data")
        if isinstance(model_list_obj, list):
            for item_obj in model_list_obj:
                if not isinstance(item_obj, dict):
                    continue
                id_obj: object = item_obj.get("id")
                if id_obj != alias:
                    continue

                # Try meta.n_ctx
                meta_obj: object = item_obj.get("meta")
                if isinstance(meta_obj, dict):
                    result = _limit_from_nested(
                        item_obj, ("meta",), ("n_ctx",)
                    )
                    if result is not None:
                        return result

                # Try max_model_len
                result = _limit_from_keys(item_obj, ("max_model_len",))
                if result is not None:
                    return result

                # Try context_length
                result = _limit_from_keys(item_obj, ("context_length",))
                if result is not None:
                    return result

                break  # matching row found but yielded nothing useful
        else:
            logger.info(
                "'data' field missing or not a list in %s", models_url
            )
    else:
        logger.info("'data' response from %s is not a JSON object", models_url)

    # --- Step 2: engine-specific fallback page -------------------------------
    probe_info = _ENGINE_PROBE_PAGES.get(entry.engine)
    if probe_info is None:
        return None

    page_path, *probe_specs = probe_info
    fallback_url: str = f"{root}{page_path}"
    fallback_data = _fetch_json(fallback_url)

    if isinstance(fallback_data, dict):
        for container_keys, leaf_keys in probe_specs:
            result = _limit_from_nested(
                fallback_data, container_keys, leaf_keys
            )
            if result is not None:
                return result
        return None

    logger.info(
        "fallback response from %s is not a JSON object", fallback_url
    )
    return None