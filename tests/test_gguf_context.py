"""Reading a GGUF file's own context length (AC-83)."""

from __future__ import annotations

import struct
from pathlib import Path

from vortex import gguf_context

gguf_context_length = gguf_context.gguf_context_length

U32, FLOAT32, BOOL, STRING, ARRAY, U64 = 4, 6, 7, 8, 9, 10


def _text(value: str) -> bytes:
    data = value.encode()
    return struct.pack("<Q", len(data)) + data


def _pair(key: str, kind: int, value: bytes) -> bytes:
    return _text(key) + struct.pack("<I", kind) + value


def _file(path: Path, *pairs: bytes, count: int | None = None) -> str:
    total = len(pairs) if count is None else count
    path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, total) + b"".join(pairs))
    return str(path)


def test_reads_the_context_length_past_every_other_kind_of_value(tmp_path: Path) -> None:
    strings = struct.pack("<IQ", STRING, 2) + _text("a") + _text("bcd")
    numbers = struct.pack("<IQ", FLOAT32, 3) + struct.pack("<3f", 1, 2, 3)
    path = _file(tmp_path / "m.gguf", _pair("general.architecture", STRING, _text("qwen4exp")),
                 _pair("tokenizer.tokens", ARRAY, strings), _pair("tokenizer.scores", ARRAY, numbers),
                 _pair("general.flag", BOOL, b"\x01"),
                 _pair("qwen4exp.context_length", U32, struct.pack("<I", 1048576)))
    assert gguf_context_length(path) == 1048576


def test_reads_a_64_bit_value(tmp_path: Path) -> None:
    path = _file(tmp_path / "m.gguf", _pair("llama.context_length", U64, struct.pack("<Q", 8192)))
    assert gguf_context_length(path) == 8192


def test_the_rope_scaling_original_length_is_not_the_context_length(tmp_path: Path) -> None:
    path = _file(tmp_path / "m.gguf", _pair("deepseek4.rope.scaling.original_context_length", U32,
                                            struct.pack("<I", 65536)))
    assert gguf_context_length(path) is None


def test_a_file_that_is_not_gguf_gives_nothing(tmp_path: Path) -> None:
    path = tmp_path / "m.gguf"
    path.write_bytes(b"not a model")
    assert gguf_context_length(str(path)) is None
    path.write_bytes(b"")
    assert gguf_context_length(str(path)) is None


def test_a_missing_file_gives_nothing(tmp_path: Path) -> None:
    assert gguf_context_length(str(tmp_path / "none.gguf")) is None


def test_damaged_files_give_nothing(tmp_path: Path) -> None:
    huge = struct.pack("<Q", 2**63)
    assert gguf_context_length(_file(tmp_path / "a.gguf", count=5)) is None, "cut short"
    assert gguf_context_length(_file(tmp_path / "b.gguf", huge)) is None, "impossible key length"
    value = _text("general.name") + struct.pack("<I", STRING) + huge
    assert gguf_context_length(_file(tmp_path / "c.gguf", value)) is None, "impossible text length"
    array = _pair("x.y", ARRAY, struct.pack("<IQ", U32, 2**62))
    assert gguf_context_length(_file(tmp_path / "d.gguf", array)) is None, "impossible array"
    unknown = _pair("x.y", 99, b"\x00" * 8)
    assert gguf_context_length(_file(tmp_path / "e.gguf", unknown)) is None, "unknown value type"
