"""Quarantined storage for uploaded files (SR-UP-03, SR-UP-04, T-01, T-02).

Files live in a private directory outside any web root, under names the SERVER generates (32
random hex characters). A user-supplied file name never reaches a path. Files are written with
mode 0600, are never executed, and are only ever read back by the worker as data.
"""

import hashlib
import os
import re
import secrets
from collections.abc import Iterable
from pathlib import Path
from typing import BinaryIO

from django.conf import settings

STORED_NAME = re.compile(r"[0-9a-f]{32}")


class FileTooLarge(Exception):
    pass


def upload_dir() -> Path:
    path = Path(settings.SLA_UPLOAD_DIR)
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path.resolve()


def path_for(stored_name: str) -> Path:
    """Resolve a stored name to a path, refusing anything that is not exactly our own format."""
    if not STORED_NAME.fullmatch(stored_name or ""):
        raise ValueError("invalid stored file name")
    base = upload_dir()
    path = (base / stored_name).resolve()
    if path.parent != base:
        raise ValueError("path escapes the upload directory")
    return path


def save_stream(chunks: Iterable[bytes], max_bytes: int | None = None) -> tuple[str, str, int]:
    """Write chunks to a new private file. Returns (stored_name, sha256 hex, size in bytes)."""
    limit = settings.SLA_MAX_UPLOAD_BYTES if max_bytes is None else max_bytes
    stored_name = secrets.token_hex(16)
    final = path_for(stored_name)
    partial = final.with_suffix(".part")
    digest = hashlib.sha256()
    size = 0
    fd = os.open(partial, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            for chunk in chunks:
                size += len(chunk)
                if size > limit:
                    raise FileTooLarge
                digest.update(chunk)
                handle.write(chunk)
        os.replace(partial, final)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
    return stored_name, digest.hexdigest(), size


def open_for_read(stored_name: str) -> BinaryIO:
    return open(path_for(stored_name), "rb")  # noqa: SIM115  (caller closes via `with`)


def delete(stored_name: str) -> None:
    path_for(stored_name).unlink(missing_ok=True)
