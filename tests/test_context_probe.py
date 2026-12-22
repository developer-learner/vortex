"""Reading the context limit a running server reports (AC-80, AC-81, AC-85).

Response shapes come from captures/omlx-v1-models.json,
captures/splash-v1-models.json and captures/engine-limit-sources.txt.
"""

from __future__ import annotations

import time
from collections.abc import Iterator

import pytest

from tests import limit_server
from vortex import context_probe
from vortex.catalog import CatalogEntry

ALIAS = "org/the-model"
LimitServer = limit_server.LimitServer
clean_limit = context_probe.clean_limit
reported_limit = context_probe.reported_limit


@pytest.fixture()
def serve() -> Iterator:
    started: list[limit_server.LimitServer] = []

    def _serve(pages: dict[str, dict]) -> limit_server.LimitServer:
        server = LimitServer(pages)
        started.append(server)
        return server

    yield _serve
    for server in started:
        server.stop()


def _entry(port: int, engine: str = "omlx", alias: str | None = ALIAS) -> CatalogEntry:
    return CatalogEntry(
        public_id="pub", runtime=engine, engine=engine, launch_command=["serve"], port=port,
        ready_url=f"http://127.0.0.1:{port}/ready",
        chat_endpoint=f"http://127.0.0.1:{port}/v1/chat/completions", upstream_alias=alias)


def _models(*rows: object) -> dict[str, dict]:
    return {"/v1/models": {"body": {"object": "list", "data": list(rows)}}}


def test_omlx_row_is_matched_by_alias_not_by_position(serve) -> None:
    rows = [{"id": "other-a", "max_model_len": 262144}, {"id": "other-b", "max_model_len": 4096},
            {"id": ALIAS, "max_model_len": 1048576}]
    assert reported_limit(_entry(serve(_models(*rows)).port)) == 1048576


def test_a_server_that_does_not_list_the_model_reports_nothing(serve) -> None:
    server = serve(_models({"id": "other", "max_model_len": 262144}))
    assert reported_limit(_entry(server.port)) is None


def test_public_id_is_the_name_when_there_is_no_alias(serve) -> None:
    server = serve(_models({"id": "other", "max_model_len": 1}, {"id": "pub", "max_model_len": 8192}))
    assert reported_limit(_entry(server.port, alias=None)) == 8192


def test_splash_and_mtplx_shape(serve) -> None:
    server = serve(_models({"id": ALIAS, "max_model_len": 131072, "context_length": 131072}))
    assert reported_limit(_entry(server.port, "splash")) == 131072


def test_context_length_alone_is_enough(serve) -> None:
    server = serve(_models({"id": ALIAS, "context_length": 65536}))
    assert reported_limit(_entry(server.port, "mlx-serve")) == 65536


def test_an_unusable_field_does_not_hide_a_usable_one(serve) -> None:
    server = serve(_models({"id": ALIAS, "max_model_len": None, "context_length": 65536}))
    assert reported_limit(_entry(server.port, "mlx-serve")) == 65536


def test_llama_cpp_uses_the_running_size_not_the_trained_size(serve) -> None:
    server = serve(_models({"id": ALIAS, "meta": {"n_ctx_train": 1048576, "n_ctx": 65536}}))
    assert reported_limit(_entry(server.port, "llama.cpp")) == 65536


def test_llama_cpp_props_answer_when_the_listed_name_differs(serve) -> None:
    """Without --alias llama-server lists the file name, not Vortex's alias."""
    pages = _models({"id": "file-00001-of-00004.gguf", "meta": {"n_ctx_train": 1048576}})
    pages["/props"] = {"body": {"default_generation_settings": {"n_ctx": 65536}}}
    assert reported_limit(_entry(serve(pages).port, "llama.cpp")) == 65536


def test_the_trained_size_alone_is_not_a_reported_limit(serve) -> None:
    server = serve(_models({"id": ALIAS, "meta": {"n_ctx_train": 1048576}}))
    assert reported_limit(_entry(server.port, "llama.cpp")) is None


def test_dspark_reports_on_its_health_page(serve) -> None:
    pages = _models({"id": ALIAS, "owned_by": "mlx-dspark"})
    pages["/health"] = {"body": {"status": "ok", "context_window": 262144}}
    assert reported_limit(_entry(serve(pages).port, "mlx-dspark")) == 262144


def test_server_wide_pages_are_not_believed_for_other_engines(serve) -> None:
    """oMLX serves several models: a server-wide number may be another model's."""
    pages = _models({"id": "other", "max_model_len": 4096})
    pages["/props"] = {"body": {"default_generation_settings": {"n_ctx": 111}}}
    pages["/health"] = {"body": {"context_window": 222}}
    assert reported_limit(_entry(serve(pages).port, "omlx")) is None


def test_vmlx_reports_no_limit(serve) -> None:
    server = serve(_models({"id": ALIAS, "object": "model", "owned_by": "vmlx-engine"}))
    assert reported_limit(_entry(server.port, "vmlx")) is None


def test_only_plausible_whole_numbers_are_limits() -> None:
    assert clean_limit(1) == 1
    assert clean_limit(10_485_760) == 10_485_760
    for bad in (None, True, "131072", 131072.0, 0, -1, 10**30, [131072], {"n": 1}):
        assert clean_limit(bad) is None, bad


def test_nonsense_answers_report_nothing(serve) -> None:
    server = serve({})
    bodies: list[object] = [None, [], "x", 7, {}, {"data": None}, {"data": "x"}, {"data": {}},
                            {"data": [None, 3, "x", []]}, {"data": [{"id": None}]},
                            {"data": [{"id": ALIAS}]}, {"data": [{"id": ALIAS, "meta": "x"}]},
                            {"data": [{"id": ALIAS, "max_model_len": "lots"}]}]
    for engine in ("omlx", "llama.cpp", "mlx-dspark"):
        for body in bodies:
            page = {"body": body}
            server.pages = {"/v1/models": page, "/props": page, "/health": page}
            assert reported_limit(_entry(server.port, engine)) is None, (engine, body)


def test_an_answer_that_is_not_json_reports_nothing(serve) -> None:
    server = serve({"/v1/models": {"raw": "<html>busy</html>"}})
    assert reported_limit(_entry(server.port)) is None


def test_an_error_status_reports_nothing(serve) -> None:
    pages = _models({"id": ALIAS, "max_model_len": 4096})
    pages["/v1/models"]["status"] = 503
    assert reported_limit(_entry(serve(pages).port)) is None


def test_a_server_that_is_down_reports_nothing(serve) -> None:
    server = serve({})
    server.stop()
    assert reported_limit(_entry(server.port)) is None


def test_a_slow_server_is_given_up_on(serve) -> None:
    pages = _models({"id": ALIAS, "max_model_len": 4096})
    pages["/v1/models"]["delay"] = 8
    began = time.monotonic()
    assert reported_limit(_entry(serve(pages).port)) is None
    assert time.monotonic() - began < 5
