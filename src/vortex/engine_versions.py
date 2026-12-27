"""Engine version scanning and update helpers for Vortex."""

from __future__ import annotations

import dataclasses
import json
import logging
import os
import plistlib
import re
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

BREW = "/opt/homebrew/bin/brew"
OMLX_APP = Path("/Applications/oMLX.app")

__all__ = [
    "BREW",
    "ENGINES",
    "OMLX_APP",
    "Engine",
    "EngineError",
    "EngineVersion",
    "read_versions",
    "run_command",
]


class EngineError(RuntimeError):
    """A failed scan or update, in words for the page."""


@dataclasses.dataclass(frozen=True)
class Engine:
    name: str
    title: str
    runtime: str
    package: str
    folder: str


@dataclasses.dataclass(frozen=True)
class EngineVersion:
    name: str
    current: str
    latest: str
    newer: bool
    url: str = ""
    sha256: str = ""


ENGINES: tuple[Engine, ...] = (
    Engine("omlx", "oMLX", "omlx", "omlx", "/Applications/oMLX.app/"),
    Engine("splash", "Splash", "splash", "incoai/tap/splash", "/opt/homebrew/Cellar/splash/"),
    Engine("mlx-serve", "mlx-serve", "mlx-serve", "ddalcu/mlx-serve/mlx-serve", "/opt/homebrew/Cellar/mlx-serve/"),
    Engine("mtplx", "MTPLX", "mtplx", "youssofal/mtplx/mtplx", "/opt/homebrew/Cellar/mtplx/"),
    Engine("llama.cpp", "llama.cpp", "llama-server", "llama.cpp", "/opt/homebrew/Cellar/llama.cpp/"),
)


def run_command(argv: list[str], timeout: float = 1800.0) -> str:
    program = argv[0] if argv else ""
    env = dict(os.environ)
    env.update({
        "HOMEBREW_NO_AUTO_UPDATE": "1",
        "HOMEBREW_NO_INSTALL_CLEANUP": "1",
        "HOMEBREW_NO_ASK": "1",
        "NONINTERACTIVE": "1",
    })
    try:
        result = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            check=False,
            stdin=subprocess.DEVNULL,
            env=env,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise EngineError(f"{program} took too long") from exc
    except OSError as exc:
        raise EngineError(f"{program} could not be started: {exc}") from exc

    if result.returncode != 0:
        stderr_lines = result.stderr.strip().splitlines() if result.stderr.strip() else []
        stdout_lines = result.stdout.strip().splitlines() if result.stdout.strip() else []
        if stderr_lines:
            message = stderr_lines[-1].strip()
        elif stdout_lines:
            message = stdout_lines[-1].strip()
        else:
            message = f"{program} failed"
        raise EngineError(message)

    return result.stdout


def _version_tuple(version: str) -> tuple[int, ...]:
    parts = re.split(r"[._]", version)
    result: list[int] = []
    for part in parts:
        digits = ""
        for ch in part:
            if ch.isdigit():
                digits += ch
            else:
                break
        if digits:
            result.append(int(digits))
    return tuple(result)


def read_versions(
    run=run_command,
    app: Path = OMLX_APP,
    refresh: bool = True,
) -> list[EngineVersion]:
    if refresh:
        run([BREW, "update", "--quiet"])

    formula_engines = [e for e in ENGINES if e.name != "omlx"]
    packages = [e.package for e in formula_engines]

    versions_by_name: dict[str, EngineVersion] = {}

    try:
        raw = run([BREW, "info", "--json=v2", "--formula", *packages])
        data = json.loads(raw)
        formulae_list = data["formulae"]

        for formula_data in formulae_list:
            matched_engine = None
            formula_name = formula_data.get("name", "")
            formula_full_name = formula_data.get("full_name", "")
            for engine in formula_engines:
                if (
                    engine.package == formula_name
                    or engine.package == formula_full_name
                ):
                    matched_engine = engine
                    break
            if matched_engine is None:
                continue

            linked_keg = formula_data.get("linked_keg", "")
            installed = formula_data.get("installed", [])

            current = ""
            if linked_keg:
                keg_parts = linked_keg.rsplit("-", 1)
                if len(keg_parts) == 2 and keg_parts[1].isdigit():
                    current = keg_parts[0]
                else:
                    current = linked_keg
            elif installed:
                last_installed = max(installed, key=lambda i: i.get("version", ""))
                current = last_installed.get("version", "")

            versions_stable = formula_data["versions"]["stable"]
            revision = formula_data.get("revision", 0)
            latest = versions_stable
            if revision != 0:
                latest = f"{versions_stable}_{revision}"

            newer = _version_tuple(latest) > _version_tuple(current)

            versions_by_name[matched_engine.name] = EngineVersion(
                name=matched_engine.name,
                current=current,
                latest=latest,
                newer=newer,
            )

        raw_cask = run([BREW, "info", "--json=v2", "--cask", "omlx"])
        cask_data = json.loads(raw_cask)
        casks = cask_data["casks"]
        first_cask = casks[0]

        omlx_latest = first_cask["version"]
        omlx_url = first_cask["url"]
        omlx_sha256 = first_cask["sha256"]

        omlx_current = ""
        try:
            info_plist_path = app / "Contents" / "Info.plist"
            with open(info_plist_path, "rb") as fh:
                plist_data = plistlib.load(fh)
            omlx_current = plist_data["CFBundleShortVersionString"]
        except (OSError, plistlib.InvalidFileException, KeyError):
            logger.debug("Could not read oMLX Info.plist at %s", app / "Contents" / "Info.plist")

        omlx_newer = _version_tuple(omlx_latest) > _version_tuple(omlx_current)

        versions_by_name["omlx"] = EngineVersion(
            name="omlx",
            current=omlx_current,
            latest=omlx_latest,
            newer=omlx_newer,
            url=omlx_url,
            sha256=omlx_sha256,
        )
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise EngineError("Homebrew's answer could not be read") from exc

    result: list[EngineVersion] = []
    for engine in ENGINES:
        ev = versions_by_name.get(engine.name)
        if ev is not None:
            result.append(ev)
    return result