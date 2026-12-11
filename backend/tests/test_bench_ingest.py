"""Optional ingestion benchmark (NFR-PERF-01). Run with:  SLA_RUN_BENCH=1 pytest -s tests/test_bench_ingest.py
Prints measurements; the only assertion is a very generous sanity ceiling."""

import os
import random
import time

import pytest

from logs.models import Event

from .factories import ingest

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(not os.environ.get("SLA_RUN_BENCH"), reason="set SLA_RUN_BENCH=1 to run"),
]


def synthetic_log(lines: int) -> bytes:
    rng = random.Random(1)
    out = []
    for i in range(lines):
        sec = i % 86400
        stamp = f"Dec  4 {sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"
        ip = f"203.0.113.{rng.randrange(1, 255)}"
        kind = rng.randrange(6)
        if kind < 3:
            out.append(
                f"{stamp} web01 sshd[{1000 + i % 500}]: Failed password for root from {ip} port {rng.randrange(1024, 65535)} ssh2"
            )
        elif kind == 3:
            out.append(
                f"{stamp} web01 sshd[{1000 + i % 500}]: Invalid user user{rng.randrange(50)} from {ip} port {rng.randrange(1024, 65535)}"
            )
        elif kind == 4:
            out.append(
                f"{stamp} web01 sshd[{1000 + i % 500}]: Accepted publickey for alice from {ip} port {rng.randrange(1024, 65535)} ssh2: ED25519 SHA256:abc"
            )
        else:
            out.append(
                f"{stamp} web01 CRON[{i}]: pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)"
            )
    return ("\n".join(out) + "\n").encode()


def test_ingest_throughput():
    data = synthetic_log(80_000)
    started = time.perf_counter()
    upload, summary = ingest(data)
    elapsed = time.perf_counter() - started
    print(
        f"\nBENCH size={len(data) / 1e6:.1f} MB lines={upload.lines_read} stored={upload.events_stored} "
        f"dups={upload.duplicates_skipped} elapsed={elapsed:.1f}s rate={upload.lines_read / elapsed:,.0f} lines/s"
    )
    assert Event.objects.count() == upload.events_stored
    assert elapsed < 300
