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