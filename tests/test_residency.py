"""Whether a served model is still in its server's memory (AC-92, AC-94).

The answer's shape comes from captures/omlx-models-status.json.
"""

from __future__ import annotations

import threading
import time

from tests import limit_server
from vortex import residency
from vortex.catalog import CatalogEntry
from vortex.lifecycle import SCAN_UNKNOWN

ALIAS = "org/the-model"
STATUS = "/v1/models/status"


def _entry(port: int = 8250, engine: str = "omlx", public_id: str = "m",
           alias: str | None = ALIAS) -> CatalogEntry:
    return CatalogEntry(
        public_id=public_id, runtime=engine, engine=engine, launch_command=["serve"], port=port,
        ready_url=f"http://127.0.0.1:{port}/ready",
        chat_endpoint=f"http://127.0.0.1:{port}/v1/chat/completions", upstream_alias=alias)


def _ask(page: dict, engine: str = "omlx", alias: str | None = ALIAS) -> tuple[bool | None, dict]:
    server = limit_server.LimitServer({STATUS: page})
    try:
        return residency.model_in_memory(_entry(server.port, engine, alias=alias)), server.hits
    finally:
        server.stop()


def _models(*rows: object) -> dict:
    return {"body": {"loaded_count": 0, "models": list(rows)}}


def test_the_row_is_matched_by_alias() -> None:
    other = {"id": "other", "loaded": True, "is_loading": False}
    mine = {"id": ALIAS, "loaded": False, "is_loading": False}
    assert _ask(_models(other, mine))[0] is False
    assert _ask(_models(other, {**mine, "loaded": True}))[0] is True
    assert _ask(_models(other))[0] is None


def test_the_public_id_is_the_name_without_an_alias() -> None:
    assert _ask(_models({"id": "m", "loaded": False, "is_loading": False}), alias=None)[0] is False


def test_a_model_that_is_loading_again_is_not_called_dropped() -> None:
    assert _ask(_models({"id": ALIAS, "loaded": False, "is_loading": True}))[0] is None


def test_dflash2_runs_on_omlx_and_other_engines_are_never_asked() -> None:
    page = _models({"id": ALIAS, "loaded": False, "is_loading": False})
    assert _ask(page, "mlx-dflash2")[0] is False
    for engine in ("splash", "mtplx", "mlx-serve", "llama.cpp", "mlx-dspark", "vmlx"):
        assert _ask(page, engine) == (None, {}), engine


def test_nonsense_and_errors_say_nothing() -> None:
    bodies: list[object] = [None, [], "x", {}, {"models": None}, {"models": [None, 3, "x"]},
                            {"models": [{"id": ALIAS}]}, {"models": [{"id": ALIAS, "loaded": "no"}]}]
    for body in bodies:
        assert _ask({"body": body})[0] is None, body
    assert _ask({"raw": "<html>busy</html>"})[0] is None
    assert _ask({"status": 503, "body": {}})[0] is None


def test_an_answer_belongs_to_one_process() -> None:
    watch = residency.Residency(read=lambda entry: False)
    assert watch.view(_entry(), 7) is None, "nothing asked yet"
    watch.check([_entry()], lambda entry: 7)
    assert watch.view(_entry(), 7) is False
    assert watch.view(_entry(), SCAN_UNKNOWN) is False, "an incomplete scan changes nothing"
    assert watch.view(_entry(), 8) is None
    assert watch.view(_entry(), None) is None
    assert watch.view(_entry(public_id="other"), 7) is None


def test_the_latest_answer_counts() -> None:
    answers = iter([False, True, None])
    watch = residency.Residency(read=lambda entry: next(answers))
    for expected in (False, True, None):
        watch.check([_entry()], lambda entry: 7)
        assert watch.view(_entry(), 7) is expected


def test_a_model_without_a_process_is_not_asked() -> None:
    asked: list[str] = []
    watch = residency.Residency(read=lambda entry: asked.append(entry.public_id))
    watch.check([_entry()], lambda entry: None)
    watch.check([_entry()], lambda entry: SCAN_UNKNOWN)
    assert asked == []


def test_one_broken_answer_does_not_stop_the_others() -> None:
    def read(entry: CatalogEntry) -> bool:
        if entry.public_id == "bad":
            raise RuntimeError("boom")
        return False

    watch = residency.Residency(read=read)
    watch.check([_entry(public_id="bad"), _entry()], lambda entry: 7)
    assert watch.view(_entry(public_id="bad"), 7) is None
    assert watch.view(_entry(), 7) is False


def test_watching_repeats_until_stopped_and_survives_a_failure() -> None:
    passes: list[int] = []
    enough = threading.Event()

    def entries() -> list[CatalogEntry]:
        passes.append(1)
        if len(passes) == 1:
            raise RuntimeError("boom")
        if len(passes) == 4:
            enough.set()
        return [_entry()]

    watch = residency.Residency(read=lambda entry: False, interval=0.01)
    began = time.monotonic()
    watch.start(entries, lambda entry: 7)
    assert time.monotonic() - began < 1, "start returns at once"
    assert enough.wait(5)
    assert watch.view(_entry(), 7) is False
    watch.stop()
    time.sleep(0.2)
    seen = len(passes)
    time.sleep(0.2)
    assert len(passes) == seen
