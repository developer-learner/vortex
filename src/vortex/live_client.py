"""The connection an answer comes in on. Closing it, however it went, ends the measuring."""

from __future__ import annotations

from types import TracebackType

import httpx

from .live_meter import Meter


class MeteredClient(httpx.AsyncClient):
    def __init__(self, meter: Meter) -> None:
        super().__init__(timeout=httpx.Timeout(300.0))
        self.meter = meter

    async def aclose(self) -> None:
        try:
            await super().aclose()
        finally:
            self.meter.end()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None = None,
        exc_value: BaseException | None = None,
        traceback: TracebackType | None = None,
    ) -> None:
        try:
            await super().__aexit__(exc_type, exc_value, traceback)
        finally:
            self.meter.end()