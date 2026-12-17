"""Upload validation that happens BEFORE anything is written to disk (FR-ING-01, SR-UP-01..02)."""

import re
from functools import lru_cache
from zoneinfo import available_timezones

from audit.services import clean
from core.exceptions import ApiProblem

ALLOWED_NAME = re.compile(r"\.(log|txt)(\.\d{1,3})?$", re.IGNORECASE)
SAMPLE_BYTES = 64 * 1024
# Containers, executables and images are refused by name so the message is clear; the NUL-byte and
# control-character checks below catch other binary content.
MAGIC = (
    (b"PK\x03\x04", "archive_not_supported", "ZIP archives"),
    (b"\x1f\x8b", "archive_not_supported", "gzip archives"),
    (b"BZh", "archive_not_supported", "bzip2 archives"),
    (b"\xfd7zXZ\x00", "archive_not_supported", "xz archives"),
    (b"7z\xbc\xaf\x27\x1c", "archive_not_supported", "7-Zip archives"),
    (b"Rar!", "archive_not_supported", "RAR archives"),
    (b"\x7fELF", "not_text", "executables"),
    (b"MZ", "not_text", "executables"),
    (b"%PDF", "not_text", "PDF documents"),
    (b"\x89PNG", "not_text", "images"),
    (b"\xff\xd8\xff", "not_text", "images"),
    (b"GIF8", "not_text", "images"),
    (b"SQLite format 3\x00", "not_text", "database files"),
)


def clean_filename(name: str) -> str:
    """Display-only file name: base name, no control characters, at most 255 characters."""
    base = (name or "").replace("\\", "/").rsplit("/", 1)[-1]
    base = clean(base, 255).strip()
    return base or "upload.log"


def check_extension(name: str) -> None:
    if not ALLOWED_NAME.search(name):
        raise ApiProblem(
            415,
            "unsupported_file_type",
            "Only .log and .txt files (for example auth.log) are accepted.",
        )


def sniff(sample: bytes) -> None:
    """Reject anything that is not plain text. Content is never executed or rendered."""
    for prefix, code, label in MAGIC:
        if sample.startswith(prefix):
            raise ApiProblem(
                415,
                code,
                f"This looks like {label}, which are not accepted. Upload the plain-text log file.",
            )
    if b"\x00" in sample:
        raise ApiProblem(
            415,
            "not_text",
            "This file is not plain text (it contains NUL bytes). "
            "UTF-16 files must be saved as UTF-8.",
        )
    if sample:
        control = sum(1 for byte in sample if byte < 0x20 and byte not in (9, 10, 13))
        if control / len(sample) > 0.02:
            raise ApiProblem(415, "not_text", "This file is not plain text.")
        broken = sample.decode("utf-8", errors="replace").count("\ufffd")
        if broken / len(sample) > 0.10:
            raise ApiProblem(415, "not_text", "This file is not valid UTF-8 text.")


@lru_cache(maxsize=1)
def _zones() -> frozenset[str]:
    return frozenset(available_timezones())


def is_valid_timezone(name: str) -> bool:
    return name in _zones()
