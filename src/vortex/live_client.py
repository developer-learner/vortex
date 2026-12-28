"""The connection an answer comes in on. Closing it, however it went, ends the measuring."""

from __future__ import annotations

from typing import Self

import httpx

from .live_meter import Meter


class MeteredClient:
    """An httpx.AsyncClient for one answer, with the meter that counts it."""

    def __init__(self, meter: Meter) -> None:
        self.meter = meter
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(300.0))

    def build_request(self, method: str, url: str, json: object) -> httpx.Request:
        return self._client.build_request(method, url, json=json)

    async def send(self, request: httpx.Request, stream: bool) -> httpx.Response:
        return await self._client.send(request, stream=stream)

    async def post(self, url: str, json: object, headers: dict[str, str]) -> httpx.Response:
        return await self._client.post(url, json=json, headers=headers)

    async def aclose(self) -> None:
        try:
            await self._client.aclose()
        finally:
            self.meter.end()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_error: object) -> None:
        await self.aclose()