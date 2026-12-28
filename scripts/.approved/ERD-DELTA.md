# ERD-DELTA v91 — live speed, how the connection is opened

## Changed acceptance criteria

- AC-127: answers are measured and unchanged (the connection).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/live_client.py` — EDIT: opens an `httpx.AsyncClient` instead of being one.

Repair diagnosis for `src/vortex/live_client.py`: it is a subclass made when the module is loaded, so the standing tests that put their own `httpx.AsyncClient` in place never see the connection | no other module is at fault: `src/vortex/app.py` uses it the same way before and after | tests/test_auto_model.py and tests/test_answers_api.py pass with the new content

Repair strategy for `src/vortex/live_client.py`: replace the file with the content in the brief

## Test-to-file mapping

* `tests/test_live_client.py::test_closing_the_connection_ends_the_measuring`
    -> `src/vortex/live_client.py`

## Task DAG

Task order: T7 (src/vortex/live_client.py)

## Coder briefs (verbatim)

### T7 — src/vortex/live_client.py (replaces)

Replace the whole content of `src/vortex/live_client.py` with exactly this:
```python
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
```
