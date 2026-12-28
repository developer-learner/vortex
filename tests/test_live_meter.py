"""One answer is counted piece by piece (AC-127)."""

from __future__ import annotations

from vortex.live_meter import Meter

TEXT = ('data: {"choices":[{"delta":{"content":"' + "né" * 20 + '"}}]}\r\n\r\n: keepalive\n\n'
        'data: {"choices":[{"delta":{"reasoning_content":"abcd"}}]}\n\ndata: [DONE]\n\n').encode()


def test_pieces_cut_anywhere_count_the_same() -> None:
    for size in (1, 7, len(TEXT)):
        ended: list[Meter] = []
        meter = Meter("m", lambda: 1.0, lambda: True, ended.append)
        for i in range(0, len(TEXT), size):
            meter.feed(TEXT[i:i + size])
        assert (meter.chars, meter.ended, ended) == (44, True, [])
        meter.end()
        assert ended == [meter]


def test_nothing_is_counted_while_the_switch_is_off() -> None:
    meter = Meter("m", lambda: 1.0, lambda: False, lambda _: None)
    meter.feed(TEXT)
    assert (meter.chars, meter.ended, meter.rate()) == (0, False, None)
