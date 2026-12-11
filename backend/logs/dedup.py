"""Deterministic de-duplication key (D-007).

Auth logs have one-second resolution, so a brute-force burst can legitimately contain
IDENTICAL lines within the same second. The key therefore includes how many identical lines
came earlier IN THE SAME FILE: re-uploading a file reproduces the same keys (duplicates are
skipped) while a genuine burst keeps distinct keys. This function's output must never change
between versions, or re-uploads would stop being recognised (a golden-value test guards it).
"""

import hashlib


def dedup_hash(source_id: int, raw_line: str, occurrence: int) -> str:
    material = f"{source_id}\x1f{occurrence}\x1f{raw_line}".encode()
    return hashlib.sha256(material).hexdigest()


class OccurrenceCounter:
    """Counts identical raw lines seen so far in one file."""

    def __init__(self):
        self._seen: dict[str, int] = {}

    def next_index(self, raw_line: str) -> int:
        index = self._seen.get(raw_line, 0)
        self._seen[raw_line] = index + 1
        return index
