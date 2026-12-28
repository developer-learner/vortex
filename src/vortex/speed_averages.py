"""Average speed of each model on real work."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .speed_store import SpeedStore, Total

SAVE_EVERY = 5.0
NOTHING: Total = [0.0, 0.0, 0.0, 0.0]


def _speed(totals: list[Total]) -> dict[str, object] | None:
    tokens, seconds, answers, guessed = (sum(t[i] for t in totals) for i in range(4))
    if not seconds:
        return None
    return {"tps": round(tokens / seconds, 1), "answers": int(answers), "about": guessed > 0}


class SpeedAverages:
    def __init__(self, path: Path | None = None, clock: Callable[[], float] = time.time) -> None:
        self._store, self._clock, self._saved = SpeedStore(path), clock, 0.0
        self.on, self._totals = self._store.load()
        self._lock = threading.RLock()

    def _days(self) -> list[str]:
        today = datetime.fromtimestamp(self._clock(), tz=UTC).astimezone().date()
        return [(today - timedelta(days=n)).isoformat() for n in range(7)]

    def add(self, model: str, kind: str, total: Total) -> None:
        with self._lock:
            kinds, days = self._totals.setdefault(model, {}), self._days()
            for key in (kind, days[0]) if kind == "alone" else (kind,):
                old = kinds.get(key, NOTHING)
                kinds[key] = [a + b for a, b in zip(old, total, strict=True)]
            for key in [k for k in kinds if k[0].isdigit() and k not in days]:
                del kinds[key]
            if abs(self._clock() - self._saved) >= SAVE_EVERY:
                self.save()

    def view(self, model: str) -> dict[str, object]:
        with self._lock:
            kinds, days = dict(self._totals.get(model, {})), self._days()
        wait = kinds.get("wait")
        return {
            "today": _speed([kinds.get(days[0], NOTHING)]),
            "week": _speed([kinds.get(day, NOTHING) for day in days]),
            "all_time": _speed([kinds.get("alone", NOTHING)]),
            "sharing": _speed([kinds.get("sharing", NOTHING)]),
            "first_word_s": round(wait[1] / wait[2], 2) if wait and wait[2] else None,
        }

    def save(self) -> None:
        with self._lock:
            self._saved = self._clock()
            self._store.save(self.on, self._totals)