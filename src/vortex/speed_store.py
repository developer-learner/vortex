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