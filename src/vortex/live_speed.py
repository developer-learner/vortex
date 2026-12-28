"""Live speed on real work: the switch, and what is being answered now."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable

from .live_meter import Meter
from .live_tally import Tally
from .speed_averages import SpeedAverages

STALE_SECONDS = 330.0  # longer than Vortex waits for a silent model


class LiveSpeed:
    def __init__(
        self, averages: SpeedAverages, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.averages, self._tally, self._clock = averages, Tally(averages), clock
        self._switched = clock()
        self._running: list[Meter] = []
        self._lock = threading.RLock()

    def switch(self, on: bool) -> None:
        with self._lock:
            if on != self.averages.on:
                self.averages.on, self._switched = on, self._clock()
                self.averages.save()

    def begin(self, model: str) -> Meter:
        """Call before a message goes to the model, and `end` or `whole` after it."""
        with self._lock:
            meter = Meter(model, self._clock, lambda: self.averages.on, self._finish)
            self._running.append(meter)
            same = self._answering(model)
            for one in same:
                one.sharing = one.sharing or len(same) > 1
            return meter

    def now(self, model: str) -> tuple[int, float | None]:
        """Answers under way, and tokens a second for each of them."""
        with self._lock:
            meters = self._answering(model)
            rates = [r for r in (m.rate() for m in meters) if r is not None]
            speed = sum(rates) / len(rates) / self._tally.size(model) if rates else None
        return len(meters), None if speed is None else round(speed, 1)

    def _answering(self, model: str) -> list[Meter]:
        now = self._clock()
        self._running = [m for m in self._running if now - m.heard < STALE_SECONDS]
        return [m for m in self._running if m.model == model]

    def _finish(self, meter: Meter) -> None:
        """Only an answer measured from start to end counts."""
        with self._lock:
            if meter not in self._running:
                return
            self._running.remove(meter)
            if self.averages.on and meter.ended and meter.began >= self._switched:
                self._tally.add(meter)