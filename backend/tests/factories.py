import hashlib
import io
import itertools
from pathlib import Path

from logs.ingest import ingest_stream
from logs.models import LogSource, Upload

FIXTURES = Path(__file__).parent / "fixtures" / "auth_log"
_counter = itertools.count(1)


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def make_source(name: str = "test-source") -> LogSource:
    return LogSource.objects.get_or_create(name=name)[0]


def make_upload(source=None, data: bytes = b"", *, tz="UTC", year=2026, log_type="auth_log"):
    source = source or make_source()
    # A unique digest per upload: the (source, sha256) constraint is for the upload flow in M3.
    digest = hashlib.sha256(data + str(next(_counter)).encode()).hexdigest()
    return Upload.objects.create(
        source=source,
        sha256=digest,
        size_bytes=len(data),
        log_type=log_type,
        timezone=tz,
        assumed_year=year,
    )


def ingest(data: bytes, *, source=None, tz="UTC", year=2026, **kwargs):
    upload = make_upload(source, data, tz=tz, year=year)
    summary = ingest_stream(upload, io.BytesIO(data), **kwargs)
    upload.refresh_from_db()
    return upload, summary


def ingest_fixture(name: str, **kwargs):
    return ingest(fixture_bytes(name), **kwargs)
