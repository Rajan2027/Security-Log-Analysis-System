"""Background ingestion worker: a PostgreSQL-backed queue (no Redis/Celery; decision D-005).

Safe to run more than once: jobs are claimed with SELECT ... FOR UPDATE SKIP LOCKED, and ingestion
is atomic and idempotent (a retried file cannot double-count events). Failure messages never
include file content.
"""

import logging
import time
from datetime import timedelta

from django.conf import settings
from django.db import close_old_connections, transaction
from django.utils import timezone as dj_timezone

from audit import actions
from audit.services import record

from . import storage
from .ingest import ingest_stream
from .models import IngestJob, JobState, UploadStatus

logger = logging.getLogger(__name__)
PERMANENT_ERRORS = (ValueError, KeyError, FileNotFoundError)  # retrying cannot help


def claim_next_job() -> IngestJob | None:
    with transaction.atomic():
        job = (
            IngestJob.objects.select_for_update(skip_locked=True)
            .filter(state=JobState.QUEUED)
            .order_by("created_at", "id")
            .first()
        )
        if job is None:
            return None
        job.state = JobState.RUNNING
        job.attempts += 1
        job.locked_at = dj_timezone.now()
        job.save(update_fields=["state", "attempts", "locked_at"])
        return job


def requeue_stale_jobs() -> int:
    """A worker that died mid-job leaves it RUNNING; give it back (or fail it after N attempts)."""
    cutoff = dj_timezone.now() - timedelta(seconds=settings.SLA_JOB_STALE_SECONDS)
    count = 0
    for job in IngestJob.objects.select_related("upload").filter(
        state=JobState.RUNNING, locked_at__lt=cutoff
    ):
        _retry_or_fail(job, "The worker stopped while processing this file.")
        count += 1
    return count


def process_job(job: IngestJob) -> None:
    upload = job.upload
    upload.refresh_from_db()
    if upload.status == UploadStatus.DONE:
        # The worker died after committing but before closing the job: nothing left to do, and
        # re-ingesting would overwrite the real counters with "all duplicates".
        job.state = JobState.DONE
        job.locked_at = None
        job.save(update_fields=["state", "locked_at"])
        return
    try:
        with storage.open_for_read(upload.stored_name) as handle:
            ingest_stream(upload, handle)
    except Exception as exc:
        logger.error("ingest job %s failed: %s", job.pk, type(exc).__name__)
        _retry_or_fail(
            job,
            f"Processing failed ({type(exc).__name__}).",
            permanent=isinstance(exc, PERMANENT_ERRORS),
        )
        return
    job.state = JobState.DONE
    job.locked_at = None
    job.last_error = ""
    job.save(update_fields=["state", "locked_at", "last_error"])
    upload.refresh_from_db()
    record(
        actions.UPLOAD_COMPLETED,
        actor=upload.uploaded_by,
        object_type="upload",
        object_id=str(upload.pk),
        details={
            "events_stored": upload.events_stored,
            "duplicates_skipped": upload.duplicates_skipped,
            "lines_failed": upload.lines_failed,
        },
    )


def _retry_or_fail(job: IngestJob, message: str, permanent: bool = False) -> None:
    upload = job.upload
    job.last_error = message[:300]
    job.locked_at = None
    if not permanent and job.attempts < settings.SLA_JOB_MAX_ATTEMPTS:
        job.state = JobState.QUEUED
        job.save(update_fields=["state", "locked_at", "last_error"])
        return
    job.state = JobState.FAILED
    job.save(update_fields=["state", "locked_at", "last_error"])
    upload.refresh_from_db()
    upload.status = UploadStatus.FAILED
    upload.error_message = message[:500]
    upload.finished_at = dj_timezone.now()
    upload.save(update_fields=["status", "error_message", "finished_at"])
    record(
        actions.UPLOAD_FAILED,
        actor=upload.uploaded_by,
        object_type="upload",
        object_id=str(upload.pk),
        details={"reason": message[:200], "attempts": job.attempts},
    )


def run(
    *,
    poll_seconds: float = 2.0,
    once: bool = False,
    max_jobs: int | None = None,
    should_stop=lambda: False,
    manage_connections: bool | None = None,
) -> int:
    """Process jobs until told to stop. Returns the number of jobs handled.

    The long-running loop drops stale database connections between jobs; a one-shot pass does
    not need to (and must not, for example inside a caller's open transaction)."""
    handled = 0
    manage = (not once) if manage_connections is None else manage_connections
    while not should_stop():
        if manage:
            close_old_connections()
        requeue_stale_jobs()
        job = claim_next_job()
        if job is not None:
            process_job(job)
            handled += 1
            if max_jobs is not None and handled >= max_jobs:
                break
            continue
        if once:
            break
        deadline = time.monotonic() + poll_seconds
        while time.monotonic() < deadline and not should_stop():
            time.sleep(0.25)
    return handled
