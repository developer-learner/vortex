"""Working a limit out from launch settings, then model files (AC-83)."""

from __future__ import annotations

import json
import struct
from pathlib import Path

from vortex import context_estimate
from vortex.catalog import CatalogEntry

estimated_limit = context_estimate.estimated_limit
launch_limit = context_estimate.launch_limit


def _entry(command: list[str], source: str | None = None, alias: str | None = None) -> CatalogEntry:
    return CatalogEntry(
        public_id="pub", runtime="r", engine="e", launch_command=command, port=8250,
        ready_url="http://127.0.0.1:8250/v1/models",
        chat_endpoint="http://127.0.0.1:8250/v1/chat/completions",
        upstream_alias=alias, source_path=source)


def _folder(path: Path, config: object) -> str:
    path.mkdir(parents=True)
    (path / "config.json").write_text(config if isinstance(config, str) else json.dumps(config))
    return str(path)


def _gguf(path: Path, size: int) -> str:
    key = b"llama.context_length"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 1) + struct.pack("<Q", len(key)) + key
                     + struct.pack("<II", 4, size))
    return str(path)


def test_every_engines_launch_flag_is_understood() -> None:
    assert launch_limit(["llama-server", "--ctx-size", "65536", "--model", "/m"]) == 65536
    assert launch_limit(["llama-server", "-m", "/m", "-c", "131072"]) == 131072
    assert launch_limit(["mtplx", "quickstart", "--context-window", "32768"]) == 32768
    assert launch_limit(["vmlx", "serve", "/m", "--max-prompt-tokens", "8192"]) == 8192
    assert launch_limit(["mlx-serve", "--ctx-size=4096"]) == 4096


def test_splash_size_suffixes() -> None:
    assert launch_limit(["splash", "serve", "--max-context", "128K"]) == 131072
    assert launch_limit(["splash", "serve", "--max-context", "100k"]) == 102400
    assert launch_limit(["splash", "serve", "--max-context", "1M"]) == 1_000_000


def test_a_flag_without_a_usable_size_is_ignored() -> None:
    assert launch_limit(["llama-server", "--ctx-size", "0"]) is None, "0 means the model's own size"
    assert launch_limit(["bash", "-c", "exec serve"]) is None
    assert launch_limit(["splash", "--max-context", "auto"]) is None
    assert launch_limit(["llama-server", "--ctx-size"]) is None
    assert launch_limit(["llama-server", "--ctx-size", "-5"]) is None
    assert launch_limit(["serve", "--port", "8000"]) is None


def test_launch_settings_beat_the_model_files(tmp_path: Path) -> None:
    source = _gguf(tmp_path / "m.gguf", 1048576)
    assert estimated_limit(_entry(["llama-server", "--ctx-size", "65536", "-m", source], source)) == 65536


def test_model_folder_config(tmp_path: Path) -> None:
    flat = _folder(tmp_path / "flat", {"max_position_embeddings": 131072})
    nested = _folder(tmp_path / "nested", {"text_config": {"max_position_embeddings": 262144}})
    other_name = _folder(tmp_path / "other", {"text_config": {"model_max_length": 1048576}})
    assert estimated_limit(_entry(["serve"], flat)) == 131072
    assert estimated_limit(_entry(["serve"], nested)) == 262144
    assert estimated_limit(_entry(["serve"], other_name)) == 1048576


def test_the_text_model_wins_over_the_outer_config(tmp_path: Path) -> None:
    source = _folder(tmp_path / "vlm", {"max_position_embeddings": 77,
                                       "text_config": {"max_position_embeddings": 262144}})
    assert estimated_limit(_entry(["serve"], source)) == 262144


def test_any_text_model_key_wins_over_the_outer_config(tmp_path: Path) -> None:
    source = _folder(tmp_path / "vlm", {"max_position_embeddings": 77,
                                       "text_config": {"model_max_length": 262144}})
    assert estimated_limit(_entry(["serve"], source)) == 262144


def test_a_model_launched_by_its_download_name(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    _folder(tmp_path / ".mtplx/models/Owner--Pack", {"max_position_embeddings": 40960})
    hub = tmp_path / ".cache/huggingface/hub/models--Owner--Hub"
    _folder(hub / "snapshots/old", {"max_position_embeddings": 111})
    _folder(hub / "snapshots/new", {"max_position_embeddings": 65536})
    (hub / "refs").mkdir()
    (hub / "refs/main").write_text("new\n")
    assert estimated_limit(_entry(["mtplx", "--model", "Owner/Pack"])) == 40960
    assert estimated_limit(_entry(["splash", "--model", "Owner/Hub"])) == 65536
    assert estimated_limit(_entry(["serve"], alias="Owner/Hub")) == 65536
    assert estimated_limit(_entry(["serve"], alias="Owner--Hub")) == 65536


def test_a_download_name_that_is_not_on_disk_gives_nothing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    hub = tmp_path / ".cache/huggingface/hub/models--Owner--Hub"
    _folder(hub / "snapshots/old", {"max_position_embeddings": 111})
    assert estimated_limit(_entry(["mtplx", "--model", "Owner/Gone"])) is None
    assert estimated_limit(_entry(["splash", "--model", "Owner/Hub"])) is None, "no current version"
    assert estimated_limit(_entry(["splash", "--draft-model", "Owner/Hub"])) is None


def test_gguf_file_and_gguf_folder(tmp_path: Path) -> None:
    model = _gguf(tmp_path / "q" / "Zed-00001-of-00002.gguf", 262144)
    _gguf(tmp_path / "q" / "mmproj-F16.gguf", 512)
    assert estimated_limit(_entry(["serve"], model)) == 262144
    assert estimated_limit(_entry(["serve"], str(tmp_path / "q"))) == 262144, "never the projector"


def test_model_path_comes_from_the_command_when_there_is_no_source_path(tmp_path: Path) -> None:
    folder = _folder(tmp_path / "m", {"max_position_embeddings": 40960})
    model = _gguf(tmp_path / "g.gguf", 8192)
    assert estimated_limit(_entry(["mlx-serve", "--model", folder])) == 40960
    assert estimated_limit(_entry(["llama-server", "-m", model])) == 8192


def test_model_dir_is_used_directly_or_through_the_alias(tmp_path: Path) -> None:
    _folder(tmp_path / "models" / "mine", {"max_position_embeddings": 40960})
    _folder(tmp_path / "models" / "other", {"max_position_embeddings": 111})
    command = ["omlx", "serve", "--model-dir", str(tmp_path / "models")]
    assert estimated_limit(_entry(command, alias="mine")) == 40960
    assert estimated_limit(_entry(command, alias="absent")) is None
    direct = ["splash", "serve", "--model", "local/x", "--model-dir", str(tmp_path / "models" / "mine")]
    assert estimated_limit(_entry(direct, alias="local/x")) == 40960


def test_a_draft_model_is_never_the_model(tmp_path: Path) -> None:
    draft = _folder(tmp_path / "draft", {"max_position_embeddings": 4096})
    assert estimated_limit(_entry(["splash", "--model", "local/x", "--draft-model", draft])) is None


def test_unusable_files_give_nothing(tmp_path: Path) -> None:
    broken = [_folder(tmp_path / "a", "{not json"), _folder(tmp_path / "b", []),
              _folder(tmp_path / "c", {"text_config": "x"}),
              _folder(tmp_path / "d", {"max_position_embeddings": "many"}), str(tmp_path / "gone")]
    for source in broken:
        assert estimated_limit(_entry(["serve"], source)) is None, source


def test_nothing_to_go_on_gives_nothing() -> None:
    assert estimated_limit(_entry(["/bin/python3", "/x/launch.py"])) is None
