"""The thinking switch on real requests through POST /v1/chat/completions (AC-134, AC-135, AC-136)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.test_answers_api import ASK, URL, _Gateway
from tests.test_auto_model import _RealChatServer
from vortex.app import build_app
from vortex.catalog import Catalog

OFF = {"chat_template_kwargs": {"enable_thinking": False}, "thinking_budget": 0}
ON = {"chat_template_kwargs": {"enable_thinking": True}}


@pytest.fixture
def gateway(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[_Gateway]:
    made = _Gateway(tmp_path, monkeypatch)
    yield made
    made.close()


@pytest.fixture
def server() -> Iterator[Callable[..., _RealChatServer]]:
    made: list[_RealChatServer] = []

    def start(status: int = 200) -> _RealChatServer:
        made.append(_RealChatServer(status=status))
        return made[-1]

    yield start
    for one in made:
        one.close()


def _switch(client: TestClient, public_id: str, on: bool) -> None:
    assert client.post(f"/api/models/{public_id}/thinking", json={"on": on}).status_code == 200


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("name", ["m1", "auto"])
def test_off_reaches_the_model_on_the_next_request(
    gateway: _Gateway, server: Callable[..., _RealChatServer], name: str, stream: bool
) -> None:
    one = server()
    client = gateway.start(one)  # type: ignore[arg-type]
    ask = {"model": name, "messages": ASK, "stream": stream}
    for on in (True, False, True):
        _switch(client, "m1", on)
        assert client.post(URL, json=ask).status_code == 200
    plain = {**ask, "model": "up/m1"}
    assert one.requests == [{**plain, **ON}, {**plain, **OFF}, {**plain, **ON}]


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("name", ["m1", "auto"])
def test_the_apps_own_choice_reaches_the_model_unchanged(
    gateway: _Gateway, server: Callable[..., _RealChatServer], name: str, stream: bool
) -> None:
    one = server()
    client = gateway.start(one)  # type: ignore[arg-type]
    _switch(client, "m1", False)
    ask = {"model": name, "messages": ASK, "stream": stream, "reasoning_effort": "high"}
    assert client.post(URL, json=ask).status_code == 200
    assert one.requests == [{**ask, "model": "up/m1"}]


@pytest.mark.parametrize("stream", [False, True])
def test_automatic_choice_uses_each_models_own_switch(
    gateway: _Gateway, server: Callable[..., _RealChatServer], stream: bool
) -> None:
    broken, good = server(500), server()
    client = gateway.start(broken, good)  # type: ignore[arg-type]
    _switch(client, "m1", False)
    assert client.post(URL, json={"model": "auto", "messages": ASK, "stream": stream}).status_code == 200
    assert broken.requests[0].items() >= OFF.items()
    assert good.requests[0].items() >= ON.items() and "thinking_budget" not in good.requests[0]


def test_the_list_shows_the_switch_and_a_restart_keeps_it(tmp_path: Path) -> None:
    def start() -> TestClient:
        entries = [_Gateway._entry("m1", 9), _Gateway._entry("m2", 10)]
        entries.append(_Gateway._entry("m3", 11).model_copy(update={"engine": "mlx-serve"}))
        return TestClient(build_app(catalog=Catalog(entries=entries), sidecar_dir=tmp_path / "side",
                                    thinking_path=tmp_path / "thinking.json"))

    def shown(client: TestClient) -> dict[str, object]:
        return {r["public_id"]: r["thinking"] for r in client.get("/api/catalog").json()["entries"]}

    client = start()
    assert shown(client) == {"m1": True, "m2": True, "m3": False}
    _switch(client, "m1", False)
    _switch(client, "m3", True)
    assert shown(client) == {"m1": False, "m2": True, "m3": True} == shown(start())
