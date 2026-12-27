"""Installing one engine: Homebrew for four, a checked download for oMLX (v80)."""

import hashlib
import plistlib
import shutil
from pathlib import Path

import pytest
from vortex.engine_install import install_engine, install_omlx
from vortex.engine_versions import BREW, EngineError, EngineVersion

IMAGE = b"a disk image"


def app_at(app: Path, version: str) -> Path:
    (app / "Contents").mkdir(parents=True)
    (app / "Contents/Info.plist").write_bytes(plistlib.dumps({"CFBundleShortVersionString": version}))
    return app


def version_of(app: Path) -> str:
    return plistlib.loads((app / "Contents/Info.plist").read_bytes())["CFBundleShortVersionString"]


class Mac:
    """Stands in for the Mac's disk-image tools; *holds* is the version inside the image."""

    def __init__(self, holds: str | None = "0.9.1", fails: str = "") -> None:
        self.holds, self.fails, self.asked = holds, fails, []

    def fetch(self, url: str, target: Path) -> None:
        self.asked.append(["fetch", url])
        target.write_bytes(IMAGE)

    def run(self, argv: list[str]) -> str:
        tool = Path(argv[0]).name
        self.asked.append([tool, *argv[1:]])
        if tool == self.fails:
            raise EngineError(f"{tool} went wrong")
        if tool == "rm":
            shutil.rmtree(argv[-1], ignore_errors=True)
        if tool == "hdiutil" and argv[1] == "attach" and self.holds:
            app_at(Path(argv[argv.index("-mountpoint") + 1]) / "oMLX.app", self.holds)
        if tool == "hdiutil" and argv[1] == "detach":
            shutil.rmtree(argv[-1], ignore_errors=True)
        if tool == "ditto":
            if not Path(argv[1]).is_dir():
                raise EngineError("ditto: no such file")
            shutil.copytree(argv[1], argv[2])
        return ""


def wanted(sha256: str | None = None) -> EngineVersion:
    return EngineVersion("omlx", "0.8.7", "0.9.1", True, "https://example.invalid/o.dmg",
                         sha256 or hashlib.sha256(IMAGE).hexdigest())


def install(mac: Mac, folder: Path, version: EngineVersion | None = None) -> Path:
    app = folder / "Applications/oMLX.app"
    if not app.exists():
        app_at(app, "0.8.7")
    install_omlx(version or wanted(), mac.run, mac.fetch, app, folder / "old")
    return app


def test_the_new_app_is_in_place_and_the_old_one_is_kept(tmp_path) -> None:
    mac = Mac()
    app = install(mac, tmp_path)
    assert version_of(app) == "0.9.1"
    assert version_of(tmp_path / "old/oMLX-0.8.7.app") == "0.8.7"
    assert mac.asked[0] == ["fetch", "https://example.invalid/o.dmg"]
    assert mac.asked[-1][:2] == ["hdiutil", "detach"]
    assert [p.name for p in app.parent.iterdir()] == ["oMLX.app"]


def test_an_older_copy_is_never_overwritten(tmp_path) -> None:
    app_at(tmp_path / "old/oMLX-0.8.7.app", "first copy")
    install(Mac(), tmp_path)
    assert version_of(tmp_path / "old/oMLX-0.8.7.app") == "first copy"
    assert version_of(tmp_path / "old/oMLX-0.8.7-2.app") == "0.8.7"


def test_a_changed_download_is_never_opened(tmp_path) -> None:
    mac = Mac()
    with pytest.raises(EngineError, match="damaged"):
        install(mac, tmp_path, wanted("0" * 64))
    assert [a[0] for a in mac.asked] == ["fetch"]
    assert version_of(tmp_path / "Applications/oMLX.app") == "0.8.7"


@pytest.mark.parametrize(("mac", "says"), [
    (Mac(fails="ditto"), "ditto went wrong"),
    (Mac(holds=None), "no such file"),
    (Mac(holds="0.8.8"), "0.8.8"),
])
def test_a_failure_leaves_the_old_app_and_closes_the_image(tmp_path, mac, says) -> None:
    with pytest.raises(EngineError, match=says):
        install(mac, tmp_path)
    assert version_of(tmp_path / "Applications/oMLX.app") == "0.8.7"
    assert mac.asked[-1][:2] == ["hdiutil", "detach"]


def test_the_old_app_comes_back_when_the_new_one_cannot_be_placed(tmp_path, monkeypatch) -> None:
    real = Path.rename

    def rename(self: Path, target: Path) -> Path:
        if self.name == ".oMLX-new.app":
            raise PermissionError("not allowed")
        return real(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(EngineError, match="not allowed"):
        install(Mac(), tmp_path)
    assert version_of(tmp_path / "Applications/oMLX.app") == "0.8.7"


@pytest.mark.parametrize(("name", "package"), [
    ("splash", "incoai/tap/splash"), ("mlx-serve", "ddalcu/mlx-serve/mlx-serve"),
    ("mtplx", "youssofal/mtplx/mtplx"), ("llama.cpp", "llama.cpp")])
def test_the_other_engines_are_upgraded_by_homebrew_one_at_a_time(name, package) -> None:
    asked: list[list[str]] = []
    install_engine(EngineVersion(name, "1.0", "2.0", True), lambda argv: asked.append(argv) or "")
    assert asked == [[BREW, "upgrade", "--formula", package]]
