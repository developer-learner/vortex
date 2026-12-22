"""Read the context length from a GGUF model file's header."""

from __future__ import annotations

import logging
import struct
from typing import BinaryIO

logger = logging.getLogger(__name__)

_MAGIC: bytes = b"GGUF"
_MAX_READ_BYTES: int = 1_000_000

_FIXED_SIZES: dict[int, int] = {
    0: 1,   # uint8
    1: 1,   # int8
    2: 2,   # uint16
    3: 2,   # int16
    4: 4,   # uint32
    5: 4,   # int32
    6: 4,   # float32
    7: 1,   # bool
    10: 8,  # uint64
    11: 8,  # int64
    12: 8,  # float64
}

_CONTEXT_LENGTH_TYPES: frozenset[int] = frozenset({4, 5, 10, 11})


def _read_exact(state: list, n: int) -> bytes:
    """Read exactly *n* bytes; raise ``ValueError`` on bad size or EOF."""
    if n > _MAX_READ_BYTES:
        raise ValueError(f"requested read of {n} bytes exceeds limit")
    fh: BinaryIO = state[0]
    data: bytes = fh.read(n)
    if len(data) != n:
        raise ValueError("unexpected end of file")
    state[1] += n
    return data


def _skip_value(state: list, type_num: int, file_size: int) -> None:
    """Advance past one value of *type_num*, raising on invalid types or OOB."""
    if type_num == 8:
        raw_len: bytes = _read_exact(state, 8)
        text_len: int = struct.unpack("<Q", raw_len)[0]
        new_offset: int = state[1] + text_len
        if new_offset > file_size:
            raise ValueError("text value extends past end of file")
        state[0].seek(new_offset)
        state[1] = new_offset
    elif type_num == 9:
        elem_raw: bytes = _read_exact(state, 4)
        elem_type: int = struct.unpack("<I", elem_raw)[0]
        count_raw: bytes = _read_exact(state, 8)
        count: int = struct.unpack("<Q", count_raw)[0]
        if elem_type == 8:
            for _ in range(count):
                _skip_value(state, 8, file_size)
        elif elem_type in _FIXED_SIZES:
            total_bytes: int = _FIXED_SIZES[elem_type] * count
            new_offset: int = state[1] + total_bytes
            if new_offset > file_size:
                raise ValueError("array extends past end of file")
            state[0].seek(new_offset)
            state[1] = new_offset
        else:
            raise ValueError(f"unsupported array element type {elem_type}")
    elif type_num in _FIXED_SIZES:
        skip_bytes: int = _FIXED_SIZES[type_num]
        new_offset: int = state[1] + skip_bytes
        if new_offset > file_size:
            raise ValueError("fixed-size value extends past end of file")
        state[0].seek(new_offset)
        state[1] = new_offset
    else:
        raise ValueError(f"unknown GGUF value type {type_num}")


def gguf_context_length(path: str) -> int | None:
    """Return the context length from the GGUF header at *path*, or ``None``."""
    try:
        with open(path, "rb") as fh:
            offset: int = 0
            state: list = [fh, offset]

            def _advance(n: int) -> bytes:
                return _read_exact(state, n)

            magic: bytes = _advance(4)
            if magic != _MAGIC:
                return None

            fh.seek(0, 2)
            file_size: int = fh.tell()

            version_raw: bytes = _advance(4)
            struct.unpack("<I", version_raw)

            tensor_count_raw: bytes = _advance(8)
            struct.unpack("<Q", tensor_count_raw)

            pair_count_raw: bytes = _advance(8)
            pair_count: int = struct.unpack("<Q", pair_count_raw)[0]

            for _ in range(pair_count):
                key_len_raw: bytes = _advance(8)
                key_len: int = struct.unpack("<Q", key_len_raw)[0]
                key_bytes: bytes = _advance(key_len)
                key: str = key_bytes.decode("utf-8")

                type_raw: bytes = _advance(4)
                type_num: int = struct.unpack("<I", type_raw)[0]

                is_target: bool = (
                    key.endswith(".context_length")
                    and key.count(".") == 1
                )

                if is_target and type_num in _CONTEXT_LENGTH_TYPES:
                    val_raw: bytes = _advance(8 if type_num >= 10 else 4)
                    fmt: str = "<Q" if type_num >= 10 else "<I"
                    value: int = struct.unpack(fmt, val_raw)[0]
                    if value > 0:
                        return value
                    _skip_value(state, type_num, file_size)
                else:
                    _skip_value(state, type_num, file_size)

            return None
    except (OSError, ValueError, struct.error) as exc:
        logger.info("failed to read GGUF context length from %s: %s", path, exc)
        return None