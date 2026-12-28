"""However an answer ends, its measuring ends with the connection (AC-127)."""

from __future__ import annotations

import asyncio

import httpx
import pytest
import respx

from vortex.live_client import MeteredClient
from vortex.live_meter import Meter

URL = "http://127.0.0.1:1/v1/chat/completions"


def test_closing_the_connection_ends_the_measuring(monkeypatch: pytest.MonkeyPatch) -> None:
    ended: list[Meter] = []
    opened: list[httpx.AsyncClient] = []

    class Tracked(httpx.AsyncClient):
        def __init__(self, **options: object) -> None:
            super().__init__(**options)  # type: ignore[arg-type]
            opened.append(self)

    monkeypatch.setattr(httpx, "AsyncClient", Tracked)

    async def use() -> None:
        first = MeteredClient(Meter("a", lambda: 1.0, lambda: True, ended.append))
        assert opened[0].timeout.read == 300 and ended == []
        reply = await first.send(first.build_request("POST", URL, json={"n": 1}), stream=True)
        assert await reply.aread() == b"ok"
        await reply.aclose()
        await first.aclose()
        with pytest.raises(httpx.ConnectError):
            async with MeteredClient(Meter("b", lambda: 1.0, lambda: True, ended.append)) as second:
                assert second.meter.model == "b"
                await second.post(URL, json={"n": 2}, headers={"X-A": "b"})

    with respx.mock:
        route = respx.post(URL).mock(side_effect=[httpx.Response(200, content=b"ok"), httpx.ConnectError("down")])
        asyncio.run(use())
        assert [c.request.content for c in route.calls] == [b'{"n":1}', b'{"n":2}']
    assert [m.model for m in ended] == ["a", "b"] and all(c.is_closed for c in opened)
