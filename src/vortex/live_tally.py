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