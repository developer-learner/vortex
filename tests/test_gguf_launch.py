"""Frozen suite v59/v61: a working llama.cpp launch for added GGUF models (AC-74..AC-78).

The flags are the ones the reference launcher
`~/.lmstudio/models/unsloth/Qwen4-35B-A3B-GGUF/start-qwen4.sh` uses, checked
against `captures/llama-server-help.txt` (llama.cpp 1.1.1-dev 8b42ea7).
"""

from __future__ import annotations

import json
from pathlib import Path

from vortex import gguf_launch
from vortex.catalog import Catalog
from vortex.catalog_synth import RUNTIME_BINARIES, synthesize_entry
from vortex.discovery import DiscoveredModel

DEFAULT_LLAMA_SERVER = gguf_launch.DEFAULT_LLAMA_SERVER
find_mmproj = gguf_launch.find_mmproj
gguf_launch_command = gguf_launch.gguf_launch_command
llama_server_binary = gguf_launch.llama_server_binary

SOURCE_BUILD = "/Users/me/src/llama.cpp/build/bin/llama-server"
SHARD = "Qwen4-35B-A3B-GGUF/UD-Q8_K_XL/Qwen4-35B-A3B-UD-Q8_K_XL-00001-of-00002.gguf"


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return path


def _value(cmd: list[str], flag: str) -> str:
    assert flag in cmd, f"{flag} missing from {cmd}"
    return cmd[cmd.index(flag) + 1]


def _qwen4(tmp_path: Path) -> tuple[Path, Path]:
    shard = _touch(tmp_path / "unsloth" / SHARD)
    mmproj = _touch(tmp_path / "unsloth" / "Qwen4-35B-A3B-GGUF" / "mmproj-F16.gguf")
    return shard, mmproj


def test_binary_defaults_to_homebrew_without_a_runtimes_file(tmp_path: Path) -> None:
    """No config/runtimes.local.json -> the Homebrew llama-server (AC-74)."""
    assert DEFAULT_LLAMA_SERVER == "/opt/homebrew/bin/llama-server"
    assert llama_server_binary(tmp_path / "runtimes.local.json") == DEFAULT_LLAMA_SERVER


def test_binary_comes_from_the_runtimes_file(tmp_path: Path) -> None:
    """The operator names another llama-server build (AC-74)."""
    config = tmp_path / "runtimes.local.json"
    config.write_text(json.dumps({"llama-server": SOURCE_BUILD}), encoding="utf-8")
    assert llama_server_binary(config) == SOURCE_BUILD


def test_an_invalid_runtimes_file_falls_back_to_homebrew(tmp_path: Path) -> None:
    """Broken JSON, a non-string or a relative path never stop Add (AC-74)."""
    config = tmp_path / "runtimes.local.json"
    for text in ("{broken", json.dumps({"llama-server": 5}),
                 json.dumps({"llama-server": "build/bin/llama-server"}), json.dumps([1])):
        config.write_text(text, encoding="utf-8")
        assert llama_server_binary(config) == DEFAULT_LLAMA_SERVER, text


def test_mmproj_is_found_above_or_beside_the_model_file(tmp_path: Path) -> None:
    """Qwen4 keeps mmproj one folder above its quant folder (AC-76)."""
    shard, mmproj = _qwen4(tmp_path)
    assert find_mmproj(str(shard)) == str(mmproj)
    single = _touch(tmp_path / "pub" / "M" / "m-Q4_K_M.gguf")
    beside = _touch(tmp_path / "pub" / "M" / "mmproj-model-f16.gguf")
    assert find_mmproj(str(single)) == str(beside)


def test_no_or_several_mmproj_files_mean_text_only(tmp_path: Path) -> None:
    """Zero or more than one projector -> no --mmproj (AC-76)."""
    alone = _touch(tmp_path / "a" / "A" / "a-Q4_K_M.gguf")
    assert find_mmproj(str(alone)) is None
    shard, _ = _qwen4(tmp_path)
    _touch(tmp_path / "unsloth" / "Qwen4-35B-A3B-GGUF" / "mmproj-BF16.gguf")
    assert find_mmproj(str(shard)) is None


def test_qwen4_launch_matches_the_reference_launcher(tmp_path: Path) -> None:
    """Vision, MTP and context are each present for Qwen4 (AC-75..AC-78)."""
    shard, mmproj = _qwen4(tmp_path)
    cmd = gguf_launch_command(SOURCE_BUILD, str(shard), 8205, alias="ud",
                              architecture="qwen4exp", max_context=1_048_576)
    assert cmd[0] == SOURCE_BUILD
    assert _value(cmd, "-m") == str(shard)
    assert _value(cmd, "--host") == "127.0.0.1"
    assert _value(cmd, "--port") == "8205"
    assert _value(cmd, "--alias") == "ud"
    assert "--jinja" in cmd
    assert _value(cmd, "-ngl") == "99"
    assert _value(cmd, "-c") == "131072"
    assert _value(cmd, "--mmproj") == str(mmproj)
    assert _value(cmd, "--spec-type") == "draft-mtp"
    assert _value(cmd, "--spec-draft-n-max") == "2"


def test_a_plain_model_gets_only_the_basic_launch(tmp_path: Path) -> None:
    """No projector, no MTP architecture, small context -> basic flags (AC-75, AC-77, AC-78)."""
    plain = _touch(tmp_path / "pub" / "P" / "p-Q4_K_M.gguf")
    cmd = gguf_launch_command(DEFAULT_LLAMA_SERVER, str(plain), 8206, alias="p",
                              architecture="llama", max_context=32768)
    assert _value(cmd, "-c") == "32768"
    assert "--mmproj" not in cmd
    assert "--spec-type" not in cmd
    assert "--jinja" in cmd
    unknown = gguf_launch_command(DEFAULT_LLAMA_SERVER, str(plain), 8206, alias="p",
                                  architecture="llama", max_context=None)
    assert "-c" not in unknown


def test_synthesized_qwen4_entry_uses_the_given_binary_and_features(tmp_path: Path) -> None:
    """Add builds the full launch for a GGUF model (AC-75)."""
    shard, mmproj = _qwen4(tmp_path)
    model = DiscoveredModel(
        key="ud", display_name="Qwen4 35B A3B UD", publisher="unsloth",
        architecture="qwen4exp", quantization="Q8_K_XL", size_bytes=62_290_657_568,
        max_context=1_048_576, fmt="gguf", source="lmstudio", path=str(shard))
    binaries = {**RUNTIME_BINARIES, "gguf": SOURCE_BUILD}
    entry = synthesize_entry(model, Catalog(), binaries=binaries, models_root=tmp_path)
    cmd = entry.launch_command
    assert cmd == gguf_launch_command(SOURCE_BUILD, str(shard), entry.port,
                                      alias=entry.upstream_alias, architecture="qwen4exp",
                                      max_context=1_048_576), "no flag repeated or added"
    assert cmd[0] == SOURCE_BUILD
    assert _value(cmd, "--port") == str(entry.port)
    assert _value(cmd, "--mmproj") == str(mmproj)
    assert _value(cmd, "--spec-type") == "draft-mtp"
    assert entry.runtime == "llama-server"


def test_add_uses_the_configured_binary_by_default(tmp_path: Path) -> None:
    """Without explicit binaries, Add launches llama_server_binary() (AC-74)."""
    plain = _touch(tmp_path / "pub" / "P" / "p-Q4_K_M.gguf")
    model = DiscoveredModel(
        key="p", display_name="p", publisher="pub", architecture="llama",
        quantization="Q4_K_M", size_bytes=4_000_000_000, max_context=32768,
        fmt="gguf", source="lmstudio", path=str(plain))
    entry = synthesize_entry(model, Catalog(), models_root=tmp_path)
    assert entry.launch_command[0] == llama_server_binary()
    for flag in ("-m", "--host", "--port", "--alias", "--jinja", "-ngl", "-c"):
        assert entry.launch_command.count(flag) == 1, flag
