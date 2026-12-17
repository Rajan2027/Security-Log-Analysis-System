"""Parse -> normalise -> de-duplicate -> store, for one upload (M2: the pure service).

In milestone M3 a background worker calls ingest_stream() for queued uploads. The whole file is
processed in ONE transaction: it either completes or leaves nothing behind (NFR-REL-01).
"""

import logging
from collections import Counter
from dataclasses import dataclass, field
from typing import BinaryIO

from django.db import transaction
from django.utils import timezone as dj_timezone

from .dedup import OccurrenceCounter, dedup_hash
from .models import Event, ParseFailure, Upload, UploadStatus
from .parsing import ParseContext, ParseFailureInfo, get_parser
from .parsing.lines import iter_log_lines
from .parsing.sanitize import neutralize

logger = logging.getLogger(__name__)
MAX_FAILURES_STORED = 1000  # protects the database from a file made entirely of garbage
FAILURE_RAW_LIMIT = 1000
BATCH_SIZE = 1000


@dataclass
class IngestSummary:
    lines_read: int = 0
    lines_blank: int = 0
    events_stored: int = 0
    duplicates_skipped: int = 0
    lines_failed: int = 0
    failures_capped: bool = False
    truncated_lines: int = 0
    year_rollovers: int = 0
    failure_reasons: Counter = field(default_factory=Counter)
    event_types: Counter = field(default_factory=Counter)


def ingest_stream(
    upload: Upload, stream: BinaryIO, *, batch_size: int = BATCH_SIZE
) -> IngestSummary:
    parser = get_parser(upload.log_type)
    ctx = ParseContext(upload.timezone, upload.assumed_year)
    occurrences = OccurrenceCounter()
    summary = IngestSummary()
    batch: list[Event] = []
    failures: list[ParseFailure] = []

    with transaction.atomic():
        # A job re-queued while its first run is still going would otherwise run twice at once.
        # Lock the row (the second run waits here until the first commits) and re-read it: if
        # the file has meanwhile been ingested there is nothing to do, and re-running would
        # overwrite the real counters with "all duplicates".
        current = Upload.objects.select_for_update().get(pk=upload.pk)
        if current.status == UploadStatus.DONE:
            upload.refresh_from_db()
            return summary
        upload.status = UploadStatus.RUNNING
        upload.started_at = dj_timezone.now()
        upload.save(update_fields=["status", "started_at"])

        for line_no, text, truncated in iter_log_lines(stream):
            if not text.strip():
                summary.lines_blank += 1
                continue
            summary.lines_read += 1
            summary.truncated_lines += truncated
            raw = neutralize(text)
            try:
                outcome = parser.parse(raw, ctx)
            except Exception as exc:  # never let one hostile line stop the file
                logger.warning("parser error on line %s: %s", line_no, type(exc).__name__)
                outcome = ParseFailureInfo("parser_error")

            if isinstance(outcome, ParseFailureInfo):
                summary.lines_failed += 1
                summary.failure_reasons[outcome.reason] += 1
                if len(failures) < MAX_FAILURES_STORED:
                    failures.append(
                        ParseFailure(
                            upload=upload,
                            line_no=line_no,
                            reason=outcome.reason,
                            raw_line=raw[:FAILURE_RAW_LIMIT],
                        )
                    )
                else:
                    summary.failures_capped = True
                continue

            summary.event_types[outcome.event_type] += 1
            batch.append(
                Event(
                    upload=upload,
                    source_id=upload.source_id,
                    line_no=line_no,
                    event_time=outcome.event_time,
                    source_ip=outcome.source_ip,
                    username=outcome.username,
                    hostname=outcome.hostname,
                    category=outcome.category,
                    event_type=outcome.event_type,
                    severity=outcome.severity,
                    protocol=outcome.protocol,
                    process=outcome.process,
                    pid=outcome.pid,
                    message=outcome.message,
                    raw_line=raw,
                    raw_truncated=truncated,
                    attributes=outcome.attributes,
                    dedup_hash=dedup_hash(upload.source_id, raw, occurrences.next_index(raw)),
                )
            )
            if len(batch) >= batch_size:
                _flush(batch, upload.source_id, summary)

        _flush(batch, upload.source_id, summary)
        ParseFailure.objects.bulk_create(failures)
        summary.year_rollovers = ctx.rollovers

        upload.lines_read = summary.lines_read
        upload.lines_blank = summary.lines_blank
        upload.events_stored = summary.events_stored
        upload.duplicates_skipped = summary.duplicates_skipped
        upload.lines_failed = summary.lines_failed
        upload.failures_capped = summary.failures_capped
        upload.year_rollovers = summary.year_rollovers
        upload.status = UploadStatus.DONE
        upload.finished_at = dj_timezone.now()
        upload.save()
    return summary


def _flush(batch: list[Event], source_id: int, summary: IngestSummary) -> None:
    if not batch:
        return
    hashes = [event.dedup_hash for event in batch]
    existing = set(
        Event.objects.filter(source_id=source_id, dedup_hash__in=hashes).values_list(
            "dedup_hash", flat=True
        )
    )
    new = [event for event in batch if event.dedup_hash not in existing]
    Event.objects.bulk_create(new, ignore_conflicts=True)  # ignore_conflicts only guards races
    summary.events_stored += len(new)
    summary.duplicates_skipped += len(batch) - len(new)
    batch.clear()
