"""Install oMLX and engine versions."""

import hashlib
import logging
import plistlib
import tempfile
from collections.abc import Callable
from pathlib import Path

import httpx

from .engine_versions import BREW, ENGINES, OMLX_APP, EngineError, EngineVersion, run_command

__all__ = ["install_engine", "install_omlx"]

log = logging.getLogger(__name__)


def download(url: str, target: Path) -> None:
    """Download a file from *url* to *target*."""
    try:
        with httpx.stream("GET", url, follow_redirects=True, timeout=60.0) as response:
            response.raise_for_status()
            with open(target, "wb") as fh:
                fh.writelines(response.iter_bytes())
    except httpx.HTTPError as exc:
        raise EngineError(f"the download failed: {exc}") from exc


def install_omlx(
    version: EngineVersion,
    run: Callable[[list[str]], str] = run_command,
    fetch: Callable[[str, Path], None] = download,
    app: Path = OMLX_APP,
    old_apps: Path | None = None,
) -> None:
    """Install a specific oMLX version."""
    if old_apps is None:
        old_apps = Path.home() / ".omlx/app-backup"
    staged = app.with_name(".oMLX-new.app")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        image = tmp / "download.dmg"
        mount = tmp / "mnt"

        # Step a: download and verify SHA-256
        fetch(version.url, image)
        with open(image, "rb") as fh:
            digest = hashlib.file_digest(fh, "sha256").hexdigest()
        if digest != version.sha256:
            raise EngineError("the download is damaged or was changed; nothing was installed")

        # Step b: clean previous staging and attach DMG
        run(["/bin/rm", "-rf", str(staged)])
        run([
            "/usr/bin/hdiutil", "attach",
            "-nobrowse", "-readonly",
            "-mountpoint", str(mount),
            str(image),
        ])

        # Step c: copy app bundle from mounted DMG, always detach
        try:
            run(["/usr/bin/ditto", str(mount / "oMLX.app"), str(staged)])
        finally:
            run(["/usr/bin/hdiutil", "detach", "-force", str(mount)])

    # Step d: verify the staged app holds the expected version
    try:
        with open(staged / "Contents/Info.plist", "rb") as fh:
            info = plistlib.load(fh)
    except Exception as exc:
        raise EngineError("the download holds no oMLX app; nothing was installed") from exc

    arrived = info.get("CFBundleShortVersionString", "")
    if arrived != version.latest:
        raise EngineError(f"the download holds {arrived}, not {version.latest}; nothing was installed")

    # Step e: swap old app out, move staged into place
    try:
        old_apps.mkdir(parents=True, exist_ok=True)
        kept = old_apps / f"oMLX-{version.current}.app"
        suffix_num = 2
        while kept.exists():
            kept = old_apps / f"oMLX-{version.current}-{suffix_num}.app"
            suffix_num += 1

        log.info("backing up current app to %s", kept)
        app.rename(kept)
        try:
            staged.rename(app)
        except OSError as rename_exc:
            log.info("restoring backed-up app after failed rename")
            kept.rename(app)
            raise rename_exc from rename_exc
    except EngineError:
        raise
    except OSError as exc:
        raise EngineError(f"oMLX could not be replaced: {exc}") from exc


def install_engine(version: EngineVersion, run: Callable[[list[str]], str] = run_command) -> None:
    """Install an engine by version."""
    if version.name == "omlx":
        install_omlx(version, run)
    else:
        package = next(engine.package for engine in ENGINES if engine.name == version.name)
        run([BREW, "upgrade", "--formula", package])