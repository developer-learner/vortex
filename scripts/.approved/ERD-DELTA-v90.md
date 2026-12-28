# ERD-DELTA v90 — live speed on real work

## Changed acceptance criteria

- AC-127: answers are measured and unchanged.
- AC-128: averages on real work.
- AC-129: the switch and measuring.
- AC-130: the Live Speed table.
- AC-131: one switch on the Speed page.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/speed_reader.py` — NEW: length and speed as a reply gives them.
- `src/vortex/speed_store.py` — NEW: the file that keeps the speeds.
- `src/vortex/speed_averages.py` — NEW: today, 7 days, all time.
- `src/vortex/live_meter.py` — NEW: one answer on its way.
- `src/vortex/live_tally.py` — NEW: a finished answer goes into the averages.
- `src/vortex/live_speed.py` — NEW: the switch and what is answered now.
- `src/vortex/live_client.py` — NEW: closing the connection ends the measuring.
- `src/vortex/live_routes.py` — NEW: GET and POST /api/live-speed.
- `src/vortex/live_ui.py` — NEW: look, switch and table.
- `src/vortex/live_script.py` — NEW: the cells.
- `src/vortex/live_page.py` — NEW: drawing and sorting.
- `src/vortex/live_switch.py` — NEW: switching and asking.
- `src/vortex/speed_ui.py` — EDIT: put both sides in the page.
- `src/vortex/app.py` — EDIT: measure each answer.

## Test-to-file mapping

* `tests/test_speed_reader.py::test_a_piece_of_a_stream_counts_thinking_answer_and_tool_calls`
    -> `src/vortex/speed_reader.py`
* `tests/test_speed_reader.py::test_the_engines_own_figures_are_read`
    -> `src/vortex/speed_reader.py`
* `tests/test_speed_reader.py::test_the_end_of_a_stream_is_seen`
    -> `src/vortex/speed_reader.py`
* `tests/test_speed_reader.py::test_anything_else_says_nothing`
    -> `src/vortex/speed_reader.py`
* `tests/test_speed_store.py::test_what_is_saved_is_read_back`
    -> `src/vortex/speed_store.py`
* `tests/test_speed_store.py::test_a_file_that_cannot_be_read_is_left_alone`
    -> `src/vortex/speed_store.py`
* `tests/test_speed_store.py::test_a_place_that_cannot_be_written_stops_nothing`
    -> `src/vortex/speed_store.py`
* `tests/test_speed_averages.py::test_an_average_is_all_tokens_over_all_writing_time`
    -> `src/vortex/speed_averages.py`
* `tests/test_speed_averages.py::test_days_leave_the_week_and_stay_in_all_time`
    -> `src/vortex/speed_averages.py`
* `tests/test_speed_averages.py::test_sharing_waiting_and_estimates_are_kept_apart`
    -> `src/vortex/speed_averages.py`
* `tests/test_speed_averages.py::test_the_averages_and_the_switch_survive_a_restart`
    -> `src/vortex/speed_averages.py`
* `tests/test_live_meter.py::test_pieces_cut_anywhere_count_the_same`
    -> `src/vortex/live_meter.py`
* `tests/test_live_meter.py::test_nothing_is_counted_while_the_switch_is_off`
    -> `src/vortex/live_meter.py`
* `tests/test_live_tally.py::test_the_models_own_count_replaces_the_estimate`
    -> `src/vortex/live_tally.py`
* `tests/test_live_tally.py::test_an_impossible_speed_is_left_out`
    -> `src/vortex/live_tally.py`
* `tests/test_live_speed.py::test_a_streamed_answer_shows_live_and_then_counts`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_the_live_speed_follows_the_last_moments_only`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_the_engines_own_time_wins_and_whole_answers_need_it`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_an_answer_that_breaks_off_does_not_count`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_an_answer_handed_over_in_one_go_has_no_speed`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_without_a_count_the_average_says_it_is_estimated`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_answers_at_the_same_time_count_as_sharing`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_the_switch_works_in_the_middle_of_an_answer`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_switching_to_the_same_side_changes_nothing`
    -> `src/vortex/live_speed.py`
* `tests/test_live_speed.py::test_an_answer_nobody_ended_is_forgotten`
    -> `src/vortex/live_speed.py`
* `tests/test_live_client.py::test_closing_the_connection_ends_the_measuring`
    -> `src/vortex/live_client.py`
* `tests/test_live_routes.py::test_models_that_are_loaded_busy_or_measured_are_listed`
    -> `src/vortex/live_routes.py`
* `tests/test_live_ui.py::test_the_switch_names_both_sides_and_the_view_starts_hidden`
    -> `src/vortex/live_ui.py`
* `tests/test_live_script.py::test_now_and_the_averages_stand_side_by_side`
    -> `src/vortex/live_script.py`
* `tests/test_live_table.py::test_the_table_is_drawn_and_sorted_by_its_heads`
    -> `src/vortex/live_page.py`
* `tests/test_live_switch.py::test_the_switch_sends_its_side_and_the_page_asks_every_second`
    -> `src/vortex/live_switch.py`
* `tests/test_live_page.py::test_the_page_has_one_switch_between_two_sides`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_page.py::test_live_speed_shows_now_and_every_average_in_one_table`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_page.py::test_a_quiet_or_starting_model_says_so`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_page.py::test_models_in_use_come_first_and_a_click_sorts`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_page.py::test_the_switch_changes_the_side_and_the_measuring`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_page.py::test_a_switch_that_fails_says_so_and_stays`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_page.py::test_live_speed_asks_every_second_and_leaves_the_test_side_alone`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_page.py::test_names_are_shown_as_text`
    -> `src/vortex/speed_ui.py`
* `tests/test_live_speed_api.py::test_a_finished_answer_counts_and_arrives_unchanged`
    -> `src/vortex/app.py`
* `tests/test_live_speed_api.py::test_a_failed_answer_leaves_nothing_under_way`
    -> `src/vortex/app.py`
* `tests/test_live_speed_api.py::test_the_switch_stops_measuring_and_keeps_the_averages`
    -> `src/vortex/app.py`
* `tests/test_live_speed_api.py::test_closing_vortex_saves_the_averages`
    -> `src/vortex/app.py`

## Task DAG

Task order: T1 (src/vortex/speed_reader.py) -> T2 (src/vortex/speed_store.py) -> T3 (src/vortex/speed_averages.py) -> T4 (src/vortex/live_meter.py) -> T5 (src/vortex/live_tally.py) -> T6 (src/vortex/live_speed.py) -> T7 (src/vortex/live_client.py) -> T8 (src/vortex/live_routes.py) -> T9 (src/vortex/live_ui.py) -> T10 (src/vortex/live_script.py) -> T11 (src/vortex/live_page.py) -> T12 (src/vortex/live_switch.py) -> T13 (src/vortex/speed_ui.py) -> T14 (src/vortex/app.py)

`src/vortex/speed_averages.py` depends on `src/vortex/speed_store.py`
`src/vortex/live_meter.py` depends on `src/vortex/speed_reader.py`
`src/vortex/live_tally.py` depends on `src/vortex/live_meter.py`, `src/vortex/speed_averages.py`
`src/vortex/live_speed.py` depends on `src/vortex/live_meter.py`, `src/vortex/live_tally.py`, `src/vortex/speed_averages.py`
`src/vortex/live_client.py` depends on `src/vortex/live_meter.py`
`src/vortex/live_routes.py` depends on `src/vortex/live_speed.py`
`src/vortex/speed_ui.py` depends on `src/vortex/live_ui.py`, `src/vortex/live_script.py`, `src/vortex/live_page.py`, `src/vortex/live_switch.py`
`src/vortex/app.py` depends on `src/vortex/live_client.py`, `src/vortex/live_routes.py`, `src/vortex/live_speed.py`, `src/vortex/speed_averages.py`

## Coder briefs (verbatim)

### T1 — src/vortex/speed_reader.py

Create `src/vortex/speed_reader.py` with exactly this content:
```python
"""Reads from a model's reply how much it wrote and how fast the engine says it was."""

from __future__ import annotations

import json
from typing import NamedTuple


class Said(NamedTuple):
    """Zero means the reply did not say. `tokens` and `seconds` are the engine's own figures."""

    chars: int = 0
    tokens: float = 0.0
    seconds: float = 0.0
    ended: bool = False


def _number(data: object, key: str) -> float:
    value = data.get(key) if isinstance(data, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    return max(float(value), 0.0)


def _length(part: object) -> int:
    """Characters written in a delta or a message: thinking, answer and tool calls."""
    if isinstance(part, str):
        return len(part)
    if isinstance(part, list):
        return sum(_length(item) for item in part)
    if not isinstance(part, dict):
        return 0
    thinking = part.get("reasoning_content") or part.get("reasoning")
    keys = ("content", "text", "tool_calls", "function", "arguments")
    return _length(thinking) + sum(_length(part.get(key)) for key in keys)


def read_reply(raw: bytes | str) -> Said:
    """One JSON reply: a whole answer or one piece of a streamed answer."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return Said()
    if not isinstance(data, dict):
        return Said()
    listed = data.get("choices")
    choices = [c for c in listed if isinstance(c, dict)] if isinstance(listed, list) else []
    timings = data.get("timings")
    seconds = _number(timings, "predicted_ms") / 1000
    counted = _number(timings, "predicted_n") if seconds else 0.0
    return Said(
        chars=sum(_length(c.get("delta") or c.get("message")) for c in choices),
        tokens=counted or _number(data.get("usage"), "completion_tokens"),
        seconds=seconds if counted else 0.0,
        ended=any(c.get("finish_reason") for c in choices),
    )


def read_line(line: bytes) -> Said:
    """One line of a streamed answer; lines that carry no answer say nothing."""
    if not line.startswith(b"data:"):
        return Said()
    body = line[5:].strip()
    return Said(ended=True) if body.strip(b"[]") == b"DONE" else read_reply(body)
```

### T2 — src/vortex/speed_store.py

Create `src/vortex/speed_store.py` with exactly this content:
```python
"""Keeps the speeds measured on real work in one small file: counts and times, never text."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

# [tokens, seconds, answers, answers whose tokens were estimated]
Total = list[float]
# model -> "alone", "sharing", "wait" or a day such as "2026-12-28" -> total
Totals = dict[str, dict[str, Total]]


class SpeedStore:
    def __init__(self, path: Path | None) -> None:
        self._path = path

    def load(self) -> tuple[bool, Totals]:
        """The switch and the totals. A file that cannot be read is left as it is."""
        if self._path is None or not self._path.exists():
            return True, {}
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            totals: Totals = {}
            for model, kinds in data["models"].items():
                totals[model] = {}
                for kind, total in kinds.items():
                    tokens, seconds, answers, guessed = (float(n) for n in total)
                    totals[model][kind] = [tokens, seconds, answers, guessed]
            return data["on"] is not False, totals
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            logger.exception("Could not read speeds from %s", self._path)
            self._path = None
            return True, {}

    def save(self, on: bool, totals: Totals) -> None:
        if self._path is None:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self._path.with_suffix(".tmp")
            temporary.write_text(json.dumps({"on": on, "models": totals}), encoding="utf-8")
            os.replace(temporary, self._path)
        except OSError:
            logger.exception("Could not save speeds to %s", self._path)
```

### T3 — src/vortex/speed_averages.py

Create `src/vortex/speed_averages.py` with exactly this content:
```python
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
```

### T4 — src/vortex/live_meter.py

Create `src/vortex/live_meter.py` with exactly this content:
```python
"""One answer on its way to an app: counts what passes and changes none of it."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

from .speed_reader import Said, read_line, read_reply

WINDOW_SECONDS = 3.0


class Meter:
    def __init__(
        self,
        model: str,
        clock: Callable[[], float],
        on: Callable[[], bool],
        finish: Callable[..., None],
    ) -> None:
        self.model, self._clock, self._on, self._finish = model, clock, on, finish
        self.began = self.heard = self.last = clock()
        self.first: float | None = None
        self.sharing = self.ended = False
        self.chars = 0
        self.tokens = self.seconds = 0.0
        self._marks: deque[tuple[float, int]] = deque()
        self._rest = b""

    def feed(self, chunk: bytes) -> None:
        self.heard = self._clock()
        if not self._on():
            self._rest = b""
            return
        *lines, self._rest = (self._rest + chunk).split(b"\n")
        for line in lines:
            self._take(read_line(line))

    def whole(self, content: bytes) -> None:
        """An answer in one piece: only the engine can say how long it wrote."""
        if self._on():
            self._take(read_reply(content))
            self.first = None
        self.end()

    def end(self) -> None:
        self._finish(self)

    def _take(self, said: Said) -> None:
        self.ended = self.ended or said.ended
        self.tokens, self.seconds = said.tokens or self.tokens, said.seconds or self.seconds
        if said.chars:
            self.first = self.heard if self.first is None else self.first
            self.last = self.heard
            self.chars += said.chars
            self._marks.append((self.heard, self.chars))

    def rate(self) -> float | None:
        """Characters a second over the last moments; None while it is too early to tell."""
        now = self._clock()
        while len(self._marks) > 1 and self._marks[1][0] <= now - WINDOW_SECONDS:
            self._marks.popleft()
        if not self._marks or now - self._marks[0][0] < 0.5:
            return None
        return (self.chars - self._marks[0][1]) / (now - self._marks[0][0])
```

### T5 — src/vortex/live_tally.py

Create `src/vortex/live_tally.py` with exactly this content:
```python
"""Puts a finished answer into the averages."""

from __future__ import annotations

from .live_meter import Meter
from .speed_averages import SpeedAverages

CHARS_PER_TOKEN = 4.0  # until the model has given a count of its own
TOO_FAST = 3000.0  # an answer handed over in one go says nothing about speed


class Tally:
    def __init__(self, averages: SpeedAverages) -> None:
        self._averages = averages
        self._sizes: dict[str, float] = {}

    def size(self, model: str) -> float:
        """Characters in one token of this model."""
        return self._sizes.get(model, CHARS_PER_TOKEN)

    def add(self, meter: Meter) -> None:
        model = meter.model
        if meter.tokens and meter.chars:
            self._sizes[model] = meter.chars / meter.tokens
        tokens, seconds = meter.tokens or meter.chars / self.size(model), meter.seconds
        if meter.first is not None:
            self._averages.add(model, "wait", [0, meter.first - meter.began, 1, 0])
            seconds = seconds or meter.last - meter.first
        if tokens and seconds and tokens / seconds < TOO_FAST:
            kind = "sharing" if meter.sharing else "alone"
            self._averages.add(model, kind, [tokens, seconds, 1, 0 if meter.tokens else 1])
```

### T6 — src/vortex/live_speed.py

Create `src/vortex/live_speed.py` with exactly this content:
```python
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
```

### T7 — src/vortex/live_client.py

Create `src/vortex/live_client.py` with exactly this content:
```python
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
```

### T8 — src/vortex/live_routes.py

Create `src/vortex/live_routes.py` with exactly this content:
```python
"""Live speed for the Speed page: the switch, the speeds now and the averages."""

from __future__ import annotations

import time
from collections.abc import Callable

from fastapi import FastAPI
from pydantic import BaseModel, StrictBool

from .catalog import Catalog
from .live_speed import LiveSpeed

LOADED_FOR_SECONDS = 5.0  # finding out what is loaded is slow, and the page asks every second


class Switch(BaseModel):
    on: StrictBool


def register_live_routes(
    app: FastAPI, catalog: Catalog, live: LiveSpeed, find_loaded: Callable[[], set[str]]
) -> None:
    known: dict[str, tuple[float, set[str]]] = {}

    def loaded() -> set[str]:
        at, found = known.get("loaded", (0.0, set()))
        if not at or time.monotonic() - at > LOADED_FOR_SECONDS:
            found = find_loaded()
            known["loaded"] = (time.monotonic(), found)
        return found

    @app.get("/api/live-speed")
    def live_view() -> dict:
        if not live.averages.on:
            return {"on": False, "models": []}
        ready, models = loaded(), []
        for entry in catalog.entries:
            jobs, now = live.now(entry.public_id)
            speeds = live.averages.view(entry.public_id)
            is_loaded = entry.public_id in ready
            if not (is_loaded or jobs or any(v is not None for v in speeds.values())):
                continue
            models.append({
                "public_id": entry.public_id,
                "display_name": entry.display_name,
                "quant": entry.quant,
                "runtime": entry.runtime,
                "ram_gb": entry.ram_estimate_gb,
                "loaded": is_loaded,
                "jobs": jobs,
                "now": now,
                **speeds,
            })
        return {"on": True, "models": models}

    @app.post("/api/live-speed")
    def live_switch(wanted: Switch) -> dict:
        live.switch(wanted.on)
        return {"on": live.averages.on}
```

### T9 — src/vortex/live_ui.py

Create `src/vortex/live_ui.py` with exactly this content:
```python
"""The Live Speed side of the Speed page: its look, the switch and the table."""

__all__ = ["LIVE_CSS", "LIVE_SWITCH", "LIVE_VIEW"]

LIVE_CSS: str = """
.view { display: flex; align-items: center; gap: 14px; margin-bottom: 14px; }
.view h2 { margin: 0; }
.tg { margin-left: auto; display: flex; align-items: center; gap: 14px; border: 0; padding: 0;
  font-size: 16px; color: var(--dim); }
.tg:hover:not(:disabled) { color: var(--dim); }
.tg i { width: 52px; height: 28px; border-radius: 14px; background: var(--line); position: relative; }
.tg i::after { content: ""; position: absolute; left: 3px; top: 3px; width: 22px; height: 22px;
  border-radius: 50%; background: var(--fg); transition: left 0.15s; }
.tg[aria-checked=true] i { background: var(--ok); }
.tg[aria-checked=true] i::after { left: 27px; }
.tg[aria-checked=false] .t, .tg[aria-checked=true] .l { color: var(--fg); font-weight: 600; }
#livehead th { cursor: pointer; user-select: none; }
#liverows b { font-size: 16px; font-weight: 600; }
#liverows .now b { font-size: 20px; color: var(--ok); min-width: 44px; }
#liverows .now .fill { background: var(--ok); }
"""

LIVE_SWITCH: str = """  <div class="view">
    <h2 id="viewname">Best picks</h2>
    <button class="tg" id="liveswitch" role="switch" aria-checked="false" aria-label="Live Speed">
      <span class="t">Test Speed</span><i></i><span class="l">Live Speed</span>
    </button>
  </div>
"""

LIVE_VIEW: str = """  <div id="liveview" style="display:none">
  <table>
    <thead id="livehead"></thead>
    <tbody id="liverows"></tbody>
  </table>
  <div class="method">
    Tokens a second on real work that goes through Vortex, with the model doing one job; below it,
    the number of answers. "Sharing" = each job when several run at once; "First word" = average
    wait; both all time. "~" = partly estimated, because the engine gave no count.<br>
    Average = tokens ÷ time spent writing. Idle time, time on Test Speed, and answers only partly
    measured are left out.
  </div>
  </div>
"""
```

### T10 — src/vortex/live_script.py

Create `src/vortex/live_script.py` with exactly this content:
```python
"""The Live Speed side of the Speed page: its script (uses the page's esc, dash and models)."""

__all__ = ["LIVE_JS"]

LIVE_JS: str = r"""
var liveOn = false, liveModels = [], liveSort = "", liveDir = -1;
var LIVE_COLS = [["display_name", "Model"], ["quant", "Quant · runtime"], ["ram_gb", "RAM"],
  ["now", "Now"], ["today", "Today"], ["week", "7 days"], ["all_time", "All time"],
  ["sharing", "Sharing"], ["first_word_s", "First word"]];

function el(id) { return document.getElementById(id); }
function liveValue(m, col) {
  var v = m[col];
  return v && v.tps != null ? v.tps : col === "display_name" ? v || m.public_id : v;
}
function whole(n) { return n >= 10 ? String(Math.round(n)) : String(n); }
function average(a) {
  if (!a) return "<td>" + dash() + "</td>";
  return "<td><b>" + (a.about ? "~" : "") + whole(a.tps) + '</b><span class="model-id">' +
    a.answers.toLocaleString("en-US") + (a.answers === 1 ? " answer" : " answers") + "</span></td>";
}
function nowCell(m) {
  if (!m.jobs) return '<td class="now"><span class="dash">' + (m.loaded ? "idle" : "not loaded") + "</span></td>";
  var usual = m.jobs > 1 ? m.sharing : m.all_time;
  var top = 1.3 * Math.max(m.now || 0, usual ? usual.tps : 0);
  return '<td class="now"><div class="bar"><b>' + (m.now == null ? "…" : whole(m.now)) +
    '</b><div class="track"><div class="fill" style="width:' + (top ? Math.round(100 * (m.now || 0) / top) : 0) +
    '%"></div></div></div><span class="model-id">answering ' + m.jobs + (m.jobs === 1 ? " job" : " jobs, each") + "</span></td>";
}
function liveRow(m) {
  return '<tr><td class="model">' + esc(m.display_name || m.public_id) + '<span class="model-id">' + esc(m.public_id) +
    "</span></td><td>" + esc(m.quant || "—") + ' <span class="dash">· ' + esc(m.runtime) + "</span></td><td>" +
    (m.ram_gb == null ? dash() : m.ram_gb + " GiB") + "</td>" + nowCell(m) + average(m.today) + average(m.week) +
    average(m.all_time) + average(m.sharing) + "<td>" + (m.first_word_s == null ? dash() : m.first_word_s + " s") + "</td></tr>";
}
"""
```

### T11 — src/vortex/live_page.py

Create `src/vortex/live_page.py` with exactly this content:
```python
"""The Live Speed side of the Speed page: drawing and sorting the table."""

__all__ = ["LIVE_PAGE_JS"]

LIVE_PAGE_JS: str = r"""
function drawLive() {
  var col = liveSort || "all_time";
  var list = liveModels.slice().sort(function (a, b) {
    if (!liveSort && (a.jobs > 0 || a.loaded) !== (b.jobs > 0 || b.loaded)) return a.jobs > 0 || a.loaded ? -1 : 1;
    var x = liveValue(a, col), y = liveValue(b, col);
    if (x == null || y == null) return x == null ? (y == null ? 0 : 1) : -1;
    return liveDir * (typeof x === "number" ? x - y : String(x).localeCompare(String(y), undefined, { numeric: true }));
  });
  el("livehead").innerHTML = "<tr>" + LIVE_COLS.map(function (c) {
    return '<th data-live="' + c[0] + '">' + c[1] +
      (c[0] === liveSort ? '<span class="arrow">' + (liveDir === 1 ? "▲" : "▼") + "</span>" : "") + "</th>";
  }).join("") + "</tr>";
  el("liverows").innerHTML = list.map(liveRow).join("") ||
    '<tr><td colspan="9" class="dash">Nothing measured yet. Speeds appear when a model answers.</td></tr>';
}
el("livehead").addEventListener("click", function (e) {
  var k = e.target.closest("th").getAttribute("data-live");
  liveDir = liveSort === k ? -liveDir : k === "display_name" || k === "quant" || k === "first_word_s" ? 1 : -1;
  liveSort = k;
  drawLive();
});
"""
```

### T12 — src/vortex/live_switch.py

Create `src/vortex/live_switch.py` with exactly this content:
```python
"""The Live Speed side of the Speed page: the switch, and asking every second."""

__all__ = ["LIVE_SWITCH_JS"]

LIVE_SWITCH_JS: str = r"""
function showLive(body) {
  liveOn = body.on;
  if (body.models) liveModels = body.models;
  el("viewname").textContent = liveOn ? "Live speed on real work" : "Best picks";
  el("liveswitch").setAttribute("aria-checked", String(liveOn));
  el("liveview").style.display = liveOn ? "block" : "none";
  el("testview").style.display = liveOn ? "none" : "block";
  if (liveOn) drawLive();
}
var liveAsked = 0;
function askLive(options) {
  var turn = ++liveAsked;
  return fetch("/api/live-speed", options).then(function (r) {
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }).then(function (body) { if (turn === liveAsked) showLive(body); });
}
function pollLive() { if (!document.hidden) askLive().catch(function () { /* poll() says it */ }); }
el("liveswitch").addEventListener("click", function () {
  askLive({ method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ on: !liveOn }) }).then(pollLive).catch(function (err) {
    el("error").textContent = "The switch did not work: " + err.message;
    el("error").style.display = "block";
  });
});
setInterval(pollLive, 1000);
pollLive();
"""
```

### T13 — src/vortex/speed_ui.py (replaces)

`src/vortex/speed_ui.py` exists and is right. Make only these 6 edits, each a
literal replacement of text that occurs once; change nothing else.

1. Replace
```
"""
```
with
```
"""

from .live_page import LIVE_PAGE_JS
from .live_script import LIVE_JS
from .live_switch import LIVE_SWITCH_JS
from .live_ui import LIVE_CSS, LIVE_SWITCH, LIVE_VIEW
```

2. Replace
```
</style>
```
with
```
""" + LIVE_CSS + """</style>
```

3. Replace
```
  <h2>Best picks</h2>
```
with
```
""" + LIVE_SWITCH + LIVE_VIEW + """  <div id="testview">
```

4. Replace
```
    out wrong and the coder slows down.</b>
```
with
```
    out wrong and the coder slows down.</b>
  </div>
```

5. Replace
```
setInterval(poll, 2000);
```
with
```
setInterval(function () { if (!liveOn) poll(); }, 2000);
```

6. Replace
```
</script>
```
with
```
""" + LIVE_JS + LIVE_PAGE_JS + LIVE_SWITCH_JS + """</script>
```

### T14 — src/vortex/app.py (replaces)

`src/vortex/app.py` exists and is right. Make these edits; change nothing else.

1. Directly before `from .manager import BusyError, Manager, MemoryConflict` insert
```
from .live_client import MeteredClient
from .live_routes import register_live_routes
from .live_speed import LiveSpeed
```
2. Directly before `from .speed_routes import register_speed_routes` insert
```
from .speed_averages import SpeedAverages
```
3. In `build_app`, directly after the parameter `engine_updates: EngineUpdates | None = None,` insert
```
    live_speed_path: Path | None = None,
```
4. Directly after `history_path = history_path or _REPO_ROOT / "data/model-history.json"` insert
```
        live_speed_path = live_speed_path or _REPO_ROOT / "data/live-speed.json"
```
5. Directly after `    history = ModelHistory(history_path)` insert
```
    live = LiveSpeed(SpeedAverages(live_speed_path))
```
6. Directly after `            residency.stop()` insert
```
            live.averages.save()
```
7. In all 4 places in `chat_completions`, replace `httpx.AsyncClient(timeout=httpx.Timeout(300.0))`
with `MeteredClient(live.begin(entry.public_id))`.
8. In both `passthrough` functions, directly before `yield chunk` and at its indentation, insert
`client.meter.feed(chunk)`.
9. In `_try_candidate`, the `async with` block ends with `except httpx.RequestError:` and
`return None`. Directly after that `return None`, still inside the `async with` block, insert
```
                        client.meter.whole(upstream.content)
```
10. Near the end of `chat_completions`, directly after the one-line
`upstream = await client.post(entry.chat_endpoint, json=forwarded, headers=...)` and at its indentation, insert
```
                client.meter.whole(upstream.content)
```
11. Directly before `    register_engine_routes(app, manager, ...)` insert
```
    register_live_routes(app, catalog, live, lambda: {e.public_id for e in manager.client_ready()})
```
Self-verify: `httpx.AsyncClient` is nowhere in the file; `MeteredClient(` occurs 4 times,
`client.meter.feed(chunk)` twice and `client.meter.whole(upstream.content)` twice.
