"""However an answer ends, its measuring ends with the connection (AC-127)."""

from __future__ import annotations

import asyncio

import pytest
from vortex.live_client import MeteredClient
from vortex.live_meter import Meter


def test_closing_the_connection_ends_the_measuring() -> None:
    ended: list[Meter] = []

    async def use() -> None:
        first = MeteredClient(Meter("a", lambda: 1.0, lambda: True, ended.append))
        assert first.timeout.read == 300 and ended == []
        await first.aclose()
        with pytest.raises(RuntimeError):
            async with MeteredClient(Meter("b", lambda: 1.0, lambda: True, ended.append)) as second:
                assert second.meter.model == "b"
                raise RuntimeError
        assert first.is_closed and second.is_closed

    asyncio.run(use())
    assert [m.model for m in ended] == ["a", "b"]
