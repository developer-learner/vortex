"""The columns of the Live Speed table (AC-130)."""

import re

from vortex.live_script import LIVE_JS


def test_now_and_the_averages_stand_side_by_side() -> None:
    names = re.findall(r'\["\w+", "([^"]+)"\]', LIVE_JS)
    assert names == ["Model", "Quant · runtime", "RAM", "Now", "Today", "7 days", "All time", "Sharing", "First word"]
