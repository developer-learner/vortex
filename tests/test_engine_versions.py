"""Reading installed and newest engine versions from Homebrew's real answers (v80)."""

import json
import plistlib
import sys
from pathlib import Path

import pytest
from vortex.engine_versions import BREW, ENGINES, EngineError, read_versions, run_command

CAPTURES = Path(__file__).resolve().parents[1] / "scripts/.approved/captures"


def an_app(folder: Path, version: str) -> Path:
    app = folder / "oMLX.app"
    (app / "Contents").mkdir(parents=True)
    (app / "Contents/Info.plist").write_bytes(plistlib.dumps({"CFBundleShortVersionString": version}))
    return app


def brew(change=None, asked=None):
    formulae = json.loads((CAPTURES / "brew-info-formulae.json").read_text())
    cask = json.loads((CAPTURES / "brew-info-omlx.json").read_text())
    if change:
        change({f["name"]: f for f in formulae["formulae"]}, formulae)

    def run(argv: list[str]) -> str:
        if asked is not None:
            asked.append(argv)
        if argv[1] == "update":
            return ""
        return json.dumps(cask if "--cask" in argv else formulae)

    return run


def test_the_five_engines_and_their_versions(tmp_path) -> None:
    found = read_versions(brew(), an_app(tmp_path, "0.8.7"))
    assert [(v.name, v.current, v.latest, v.newer) for v in found] == [
        ("omlx", "0.8.7", "0.8.9", True),
        ("splash", "1.7.6", "1.9.2", True),
        ("mlx-serve", "26.9.6", "26.12.6", True),
        ("mtplx", "2.13.3", "3.2.0", True),
        ("llama.cpp", "1.1.0", "1.2.0", True),
    ]
    assert found[0].url.endswith("/oMLX-0.8.9-macos26-27.dmg") and len(found[0].sha256) == 64
    assert found[1].url == "" and found[1].sha256 == ""


def test_each_engine_knows_its_title_runtime_and_folder() -> None:
    assert [(e.name, e.title, e.runtime, e.folder) for e in ENGINES] == [
        ("omlx", "oMLX", "omlx", "/Applications/oMLX.app/"),
        ("splash", "Splash", "splash", "/opt/homebrew/Cellar/splash/"),
        ("mlx-serve", "mlx-serve", "mlx-serve", "/opt/homebrew/Cellar/mlx-serve/"),
        ("mtplx", "MTPLX", "mtplx", "/opt/homebrew/Cellar/mtplx/"),
        ("llama.cpp", "llama.cpp", "llama-server", "/opt/homebrew/Cellar/llama.cpp/"),
    ]


def test_versions_are_compared_as_numbers(tmp_path) -> None:
    def change(by_name, _answer) -> None:
        by_name["splash"].update(linked_keg="1.10.0", versions={"stable": "1.9.2"})
        by_name["mtplx"].update(linked_keg="3.2.0")
        by_name["llama.cpp"].update(linked_keg="1.2.0", revision=2)

    found = {v.name: v for v in read_versions(brew(change), an_app(tmp_path, "0.8.10"))}
    assert not found["omlx"].newer and not found["splash"].newer and not found["mtplx"].newer
    assert found["llama.cpp"].newer and found["llama.cpp"].latest == "1.2.0_2"


def test_an_engine_that_is_not_installed_is_left_out(tmp_path) -> None:
    def change(by_name, _answer) -> None:
        by_name["mtplx"].update(linked_keg=None, installed=[])
        by_name["splash"].update(linked_keg=None, installed=[{"version": "1.6.0"}, {"version": "1.7.6"}])

    found = read_versions(brew(change), tmp_path / "missing.app")
    assert [(v.name, v.current) for v in found] == [
        ("splash", "1.7.6"), ("mlx-serve", "26.9.6"), ("llama.cpp", "1.1.0")]


def test_homebrew_is_refreshed_first_only_when_asked(tmp_path) -> None:
    app = an_app(tmp_path, "0.8.7")
    asked: list[list[str]] = []
    read_versions(brew(asked=asked), app)
    assert asked[0] == [BREW, "update", "--quiet"]
    assert [a[1:4] for a in asked[1:]] == [["info", "--json=v2", "--formula"], ["info", "--json=v2", "--cask"]]
    assert asked[1][4:] == ["incoai/tap/splash", "ddalcu/mlx-serve/mlx-serve", "youssofal/mtplx/mtplx", "llama.cpp"]
    asked.clear()
    read_versions(brew(asked=asked), app, refresh=False)
    assert [a[1] for a in asked] == ["info", "info"]


@pytest.mark.parametrize("answer", ["", "[]", "{}", '{"formulae": [{}], "casks": [{}]}'])
def test_an_unreadable_answer_is_an_engine_error(tmp_path, answer) -> None:
    with pytest.raises(EngineError, match="could not be read"):
        read_versions(lambda _argv: answer, an_app(tmp_path, "0.8.7"))


def test_a_command_returns_its_output_and_keeps_old_versions() -> None:
    code = ("import os; print([os.environ.get('HOMEBREW_NO_' + n) for n in "
            "('AUTO_UPDATE', 'INSTALL_CLEANUP', 'ASK')], bool(os.environ.get('PATH')))")
    assert run_command([sys.executable, "-c", code]).strip() == "['1', '1', '1'] True"


def test_a_failing_command_says_its_last_line() -> None:
    code = "import sys; print('first\\nError: no space left\\n', file=sys.stderr); sys.exit(3)"
    with pytest.raises(EngineError, match="^Error: no space left$"):
        run_command([sys.executable, "-c", code])
    with pytest.raises(EngineError, match="could not be started"):
        run_command(["/nowhere/brew"])
    with pytest.raises(EngineError, match="took too long"):
        run_command([sys.executable, "-c", "while True: pass"], timeout=0.3)
