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