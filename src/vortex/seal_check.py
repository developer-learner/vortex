"""Is the wall around Splash holding?   python -m vortex.seal_check   (macOS, from src/)

Runs the attempts in seal_escape.py.txt twice, behind the wall and without it: an attempt
that fails in both places proves nothing about the wall.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from .seal import sandbox_prefix

PYTHON = "/opt/homebrew/opt/splash/libexec/python/bin/python3"
ATTEMPTS = Path(__file__).with_name("seal_escape.py.txt")


def attempts(prefix: list[str]) -> dict[str, str]:
    """What came of each attempt, by name."""
    command = [*prefix, PYTHON, "-I", "-c", ATTEMPTS.read_text(encoding="utf-8")]
    done = subprocess.run(command, capture_output=True, text=True, timeout=90, cwd="/", check=True)
    result: dict[str, str] = json.loads(done.stdout.strip().splitlines()[-1])
    return result


def main() -> int:
    """Print every attempt; 0 when nothing got out and everything needed still works."""
    inside, outside = attempts(sandbox_prefix(8301)), attempts([])
    bad = 0
    for name, outcome in inside.items():
        through = outcome == "GOT THROUGH"
        fine = through if name.startswith("MUST WORK") else not through
        bad += not fine
        note = "" if outside[name] == "GOT THROUGH" else "  (fails without the wall too: proves nothing)"
        print("ok " if fine else "BAD", f"{name:34}", outcome[:60], note)
    print("sealed" if not bad else f"NOT SEALED: {bad}")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
