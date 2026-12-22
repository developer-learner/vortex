"""Probe upstream servers for the context window they report."""

from __future__ import annotations

import logging

import httpx

from .catalog import CatalogEntry

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS: float = 2.0

_SERVER_PAGES: dict[str, tuple[str, tuple[str, ...]]] = {
    "llama.cpp": ("/props", ("default_generation_settings", "n_ctx")),
    "mlx-dspark": ("/health", ("context_window",)),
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


def _value_at_key_path(data: object, key_path: tuple[str, ...]) -> object:
    """Walk *key_path* through nested dicts and return the final value or ``None``."""
    current: object = data
    for key in key_path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _limit_at_key_path(data: object, key_path: tuple[str, ...]) -> int | None:
    """Walk *key_path* through nested dicts and return the first accepted limit."""
    return clean_limit(_value_at_key_path(data, key_path))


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

                result = _limit_at_key_path(item_obj, ("meta", "n_ctx"))
                if result is not None:
                    return result

                result = _limit_at_key_path(item_obj, ("max_model_len",))
                if result is not None:
                    return result

                result = _limit_at_key_path(item_obj, ("context_length",))
                if result is not None:
                    return result

                break  # matching row found but yielded nothing useful
        else:
            logger.info(
                "'data' field missing or not a list in %s", models_url
            )
    else:
        logger.info("'data' response from %s is not a JSON object", models_url)

    # --- Step 2: engine-specific server-wide page ----------------------------
    page_entry = _SERVER_PAGES.get(entry.engine)
    if page_entry is None:
        return None

    page_path, key_path = page_entry
    page_url: str = f"{root}{page_path}"
    page_data = _fetch_json(page_url)

    if page_data is not None:
        result = _limit_at_key_path(page_data, key_path)
        if result is not None:
            return result
    else:
        logger.info(
            "server page response from %s is not usable", page_url
        )

    return None