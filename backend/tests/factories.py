import hashlib
import io
import itertools
from pathlib import Path

from logs import storage
from logs.ingest import ingest_stream
from logs.models import IngestJob, LogSource, Upload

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


def make_queued_upload(data: bytes = b"", *, source_name="queued-source", tz="UTC", year=2026):
    """A stored file plus Upload and IngestJob rows, as the upload endpoint would create them."""
    stored_name, sha256, size = storage.save_stream([data])
    upload = Upload.objects.create(
        source=make_source(source_name),
        stored_name=stored_name,
        sha256=sha256,
        size_bytes=size,
        original_filename="auth.log",
        log_type="auth_log",
        timezone=tz,
        assumed_year=year,
    )
    IngestJob.objects.create(upload=upload)
    return upload


# ---- event datasets for search tests ------------------------------------------------------
import random  # noqa: E402
from datetime import UTC, datetime, timedelta  # noqa: E402

from logs.models import Event  # noqa: E402

SEED_IPS = ["203.0.113.5", "203.0.113.77", "198.51.100.9", "2001:db8::5", "192.0.2.1", None]
SEED_USERS = ["root", "admin", "alice", "bob", "deploy", "' OR 1=1 --", ""]
SEED_HOSTS = ["web01", "web02", "db01"]
SEED_TYPES = [
    ("auth.failed_password", "authentication", "low"),
    ("auth.login_success", "authentication", "info"),
    ("auth.invalid_user", "authentication", "low"),
    ("session.opened", "session", "info"),
    ("privilege.sudo_command", "privilege", "info"),
    ("log.unclassified", "other", "info"),
]
SEED_SEVERITIES = ["info", "low", "medium", "high", "critical"]
SEED_WORDS = ["Failed", "password", "for", "root", "from", "port", "ssh2", "session", "opened",
              "100%_done", "Accepted", "publickey", "invalid", "user"]  # fmt: skip
SEED_BASE = datetime(2026, 12, 4, 0, 0, 0, tzinfo=UTC)


def seed_events(count: int = 300, seed: int = 11) -> list[Event]:
    """Deterministic, deliberately tie-heavy events across two sources and two uploads."""
    rng = random.Random(seed)
    uploads = [
        make_upload(make_source("seed-a"), b"seed-a", tz="UTC"),
        make_upload(make_source("seed-b"), b"seed-b", tz="UTC"),
    ]
    events = []
    for index in range(count):
        upload = rng.choice(uploads)
        event_type, category, _ = rng.choice(SEED_TYPES)
        events.append(
            Event(
                upload=upload,
                source=upload.source,
                line_no=index + 1,
                event_time=SEED_BASE + timedelta(minutes=rng.randrange(0, 40) * 7),
                source_ip=rng.choice(SEED_IPS),
                username=rng.choice(SEED_USERS),
                hostname=rng.choice(SEED_HOSTS),
                category=category,
                event_type=event_type,
                severity=rng.choice(SEED_SEVERITIES),
                message=" ".join(rng.choice(SEED_WORDS) for _ in range(rng.randrange(2, 7))),
                raw_line=f"raw line {index}",
                dedup_hash=f"{index:064d}",
            )
        )
    Event.objects.bulk_create(events)
    return list(Event.objects.order_by("id"))
