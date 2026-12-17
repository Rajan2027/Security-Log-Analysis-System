"""Bounded, safe line reading (SR-PAR-02, T-05).

Lines are split on LF ONLY. Splitting on other Unicode separators (U+2028, U+0085, ...) would
let an attacker forge extra log lines from a single physical line. Over-long lines are cut at
MAX_LINE_BYTES (and flagged) without ever holding them fully in memory.
"""

from collections.abc import Iterator
from typing import BinaryIO

MAX_LINE_BYTES = 8192


def iter_log_lines(
    stream: BinaryIO, max_bytes: int = MAX_LINE_BYTES
) -> Iterator[tuple[int, str, bool]]:
    """Yield (line_number, text, truncated). Invalid UTF-8 becomes visible \\xNN escapes."""
    line_no = 0
    while True:
        chunk = stream.readline(max_bytes + 1)
        if not chunk:
            return
        line_no += 1
        truncated = False
        if len(chunk) > max_bytes and not chunk.endswith(b"\n"):
            truncated = True
            chunk = chunk[:max_bytes]
            while True:  # discard the rest of the physical line in bounded pieces
                rest = stream.readline(65536)
                if not rest or rest.endswith(b"\n"):
                    break
        chunk = chunk.removesuffix(b"\n").removesuffix(b"\r")
        if line_no == 1:
            chunk = chunk.removeprefix(b"\xef\xbb\xbf")  # UTF-8 byte-order mark
        yield line_no, chunk.decode("utf-8", errors="backslashreplace"), truncated
