"""Read the context length from a GGUF model file's header."""

from __future__ import annotations

import logging
import os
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


class _Header:
    """Reads little-endian values from an open GGUF file stream."""

    def __init__(self, stream: BinaryIO, file_size: int) -> None:
        self._stream = stream
        self._file_size = file_size

    def take(self, count: int) -> bytes:
        """Read exactly *count* bytes from the current position."""
        if count > _MAX_READ_BYTES:
            raise ValueError(f"requested read of {count} bytes exceeds limit")
        data = self._stream.read(count)
        if len(data) != count:
            raise ValueError("unexpected end of file")
        return data

    def number(self, layout: str) -> int:
        """Read one integer using *layout* and unpack it."""
        size = struct.calcsize(layout)
        return struct.unpack(layout, self.take(size))[0]

    def skip(self, count: int) -> None:
        """Move forward by *count* bytes without reading them."""
        new_pos = self._stream.tell() + count
        if new_pos > self._file_size:
            raise ValueError("value extends past end of file")
        self._stream.seek(new_pos)

    def skip_value(self, kind: int) -> None:
        """Skip one value whose type number is *kind*."""
        if kind == 8:
            text_len = self.number("<Q")
            self.skip(text_len)
        elif kind == 9:
            elem_type = self.number("<I")
            count = self.number("<Q")
            if elem_type == 8:
                for _ in range(count):
                    self.skip_value(8)
            elif elem_type in _FIXED_SIZES:
                self.skip(_FIXED_SIZES[elem_type] * count)
            else:
                raise ValueError(f"unsupported array element type {elem_type}")
        elif kind in _FIXED_SIZES:
            self.skip(_FIXED_SIZES[kind])
        else:
            raise ValueError(f"unknown GGUF value type {kind}")


def _read_exact(stream: BinaryIO, count: int) -> bytes:
    """Read exactly *count* bytes from *stream*."""
    if count > _MAX_READ_BYTES:
        raise ValueError(f"requested read of {count} bytes exceeds limit")
    data = stream.read(count)
    if len(data) != count:
        raise ValueError("unexpected end of file")
    return data


def _skip_value(stream: BinaryIO, type_num: int, file_size: int) -> None:
    """Advance past one value of *type_num*, raising on invalid types or OOB."""
    if type_num == 8:
        raw_len = _read_exact(stream, 8)
        text_len = struct.unpack("<Q", raw_len)[0]
        new_offset = stream.tell() + text_len
        if new_offset > file_size:
            raise ValueError("text value extends past end of file")
        stream.seek(new_offset)
    elif type_num == 9:
        elem_raw = _read_exact(stream, 4)
        elem_type = struct.unpack("<I", elem_raw)[0]
        count_raw = _read_exact(stream, 8)
        count = struct.unpack("<Q", count_raw)[0]
        if elem_type == 8:
            for _ in range(count):
                _skip_value(stream, 8, file_size)
        elif elem_type in _FIXED_SIZES:
            total_bytes = _FIXED_SIZES[elem_type] * count
            new_offset = stream.tell() + total_bytes
            if new_offset > file_size:
                raise ValueError("array extends past end of file")
            stream.seek(new_offset)
        else:
            raise ValueError(f"unsupported array element type {elem_type}")
    elif type_num in _FIXED_SIZES:
        skip_bytes = _FIXED_SIZES[type_num]
        new_offset = stream.tell() + skip_bytes
        if new_offset > file_size:
            raise ValueError("fixed-size value extends past end of file")
        stream.seek(new_offset)
    else:
        raise ValueError(f"unknown GGUF value type {type_num}")


def gguf_context_length(path: str) -> int | None:
    """Return the context length from the GGUF header at *path*, or ``None``."""
    try:
        file_size = os.path.getsize(path)
        with open(path, "rb") as fh:
            header = _Header(fh, file_size)

            magic = header.take(4)
            if magic != _MAGIC:
                return None

            header.number("<I")
            header.number("<Q")
            pair_count = header.number("<Q")

            for _ in range(pair_count):
                key_len = header.number("<Q")
                key = header.take(key_len).decode("utf-8")
                type_num = header.number("<I")

                is_target = (
                    key.endswith(".context_length")
                    and key.count(".") == 1
                )

                if is_target and type_num in _CONTEXT_LENGTH_TYPES:
                    layout = "<Q" if type_num >= 10 else "<I"
                    value = header.number(layout)
                    if value > 0:
                        return value
                    header.skip_value(type_num)
                else:
                    header.skip_value(type_num)

            return None
    except (OSError, ValueError, struct.error) as exc:
        logger.info("failed to read GGUF context length from %s: %s", path, exc)
        return None