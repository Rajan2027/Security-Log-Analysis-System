from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from audit import actions
from audit.models import AuditRecord
from logs import storage, worker
from logs.models import Event, IngestJob, JobState, Upload, UploadStatus

from .factories import fixture_bytes, make_queued_upload

pytestmark = pytest.mark.django_db


def queued(name="clean.log", **kw):
    return make_queued_upload(fixture_bytes(name), **kw)


class TestClaiming:
    def test_jobs_are_claimed_oldest_first_and_only_once(self):
        first = queued(source_name="a")
        second = queued("bruteforce.log", source_name="b")
        claimed = worker.claim_next_job()
        assert claimed.upload_id == first.pk
        assert (claimed.state, claimed.attempts) == (JobState.RUNNING, 1) and claimed.locked_at
        assert worker.claim_next_job().upload_id == second.pk
        assert worker.claim_next_job() is None

    def test_nothing_queued_means_nothing_claimed(self):
        assert worker.claim_next_job() is None
        assert worker.run(once=True) == 0


class TestProcessing:
    def test_success_marks_everything_done_and_audits(self):
        upload = queued()
        assert worker.run(once=True) == 1
        upload.refresh_from_db()
        job = IngestJob.objects.get(upload=upload)
        assert (upload.status, upload.events_stored, job.state) == (
            UploadStatus.DONE,
            12,
            JobState.DONE,
        )
        assert Event.objects.filter(upload=upload).count() == 12
        done = AuditRecord.objects.get(action=actions.UPLOAD_COMPLETED)
        assert done.object_id == str(upload.pk) and done.details["events_stored"] == 12

    def test_one_pass_handles_every_queued_job(self):
        for index in range(3):
            queued(source_name=f"s{index}")
        assert worker.run(once=True) == 3
        assert Upload.objects.filter(status=UploadStatus.DONE).count() == 3

    def test_max_jobs_limits_a_run(self):
        for index in range(3):
            queued(source_name=f"s{index}")
        assert worker.run(once=True, max_jobs=2) == 2
        assert IngestJob.objects.filter(state=JobState.QUEUED).count() == 1

    def test_stop_request_ends_the_loop_immediately(self):
        queued()
        assert worker.run(should_stop=lambda: True, manage_connections=False) == 0
        assert IngestJob.objects.get().state == JobState.QUEUED

    def test_management_command_runs_one_pass(self, capsys):
        queued()
        call_command("run_worker", "--once")
        assert "Worker stopped after 1 job(s)." in capsys.readouterr().out
        assert Upload.objects.get().status == UploadStatus.DONE


class TestFailures:
    def test_transient_errors_are_retried_then_the_upload_fails_without_leaking_content(
        self, monkeypatch
    ):
        upload = queued()

        def boom(*args, **kwargs):
            raise RuntimeError("disk exploded SECRET-FILE-CONTENT")

        monkeypatch.setattr(worker, "ingest_stream", boom)
        worker.run(once=True)  # one pass keeps claiming the re-queued job until attempts run out
        job = IngestJob.objects.get(upload=upload)
        upload.refresh_from_db()
        assert (job.state, job.attempts) == (JobState.FAILED, 3)
        assert upload.status == UploadStatus.FAILED and upload.finished_at
        assert upload.error_message == "Processing failed (RuntimeError)."
        shown = str([upload.error_message, job.last_error, list(AuditRecord.objects.values())])
        assert "SECRET-FILE-CONTENT" not in shown
        assert AuditRecord.objects.filter(action=actions.UPLOAD_FAILED).count() == 1
        assert Event.objects.count() == 0

    def test_a_retry_that_succeeds_completes_normally(self, monkeypatch):
        upload = queued()
        real = worker.ingest_stream
        calls = {"n": 0}

        def flaky(up, handle):
            calls["n"] += 1
            if calls["n"] == 1:
                raise ConnectionError("database went away")
            return real(up, handle)

        monkeypatch.setattr(worker, "ingest_stream", flaky)
        worker.run(once=True)
        upload.refresh_from_db()
        assert (calls["n"], upload.status, upload.events_stored) == (2, UploadStatus.DONE, 12)
        assert IngestJob.objects.get().attempts == 2

    def test_a_missing_file_fails_at_once_without_retrying(self):
        upload = queued()
        storage.delete(upload.stored_name)
        worker.run(once=True)
        assert IngestJob.objects.get().attempts == 1
        upload.refresh_from_db()
        assert upload.status == UploadStatus.FAILED and "FileNotFoundError" in upload.error_message

    def test_an_unknown_time_zone_fails_at_once(self):
        upload = queued(tz="Not/AZone")
        worker.run(once=True)
        upload.refresh_from_db()
        assert upload.status == UploadStatus.FAILED and IngestJob.objects.get().attempts == 1
        assert Event.objects.count() == 0

    @pytest.mark.parametrize("name", ["../../etc/passwd", "", "A" * 32, "x" * 31])
    def test_a_tampered_stored_name_is_never_opened(self, name):
        upload = queued()
        Upload.objects.filter(pk=upload.pk).update(stored_name=name)
        worker.run(once=True)
        upload.refresh_from_db()
        assert upload.status == UploadStatus.FAILED and "ValueError" in upload.error_message
        assert IngestJob.objects.get().attempts == 1

    def test_one_failed_job_does_not_stop_the_others(self, monkeypatch):
        bad = queued(source_name="bad", tz="Not/AZone")
        good = queued(source_name="good")
        worker.run(once=True)
        bad.refresh_from_db()
        good.refresh_from_db()
        assert (bad.status, good.status) == (UploadStatus.FAILED, UploadStatus.DONE)


class TestStaleJobs:
    def age(self, job, seconds=10_000):
        IngestJob.objects.filter(pk=job.pk).update(
            locked_at=timezone.now() - timedelta(seconds=seconds)
        )

    def test_a_job_abandoned_by_a_dead_worker_is_given_back(self):
        upload = queued()
        job = worker.claim_next_job()
        self.age(job)
        assert worker.requeue_stale_jobs() == 1
        assert IngestJob.objects.get().state == JobState.QUEUED
        assert worker.run(once=True) == 1
        upload.refresh_from_db()
        assert upload.status == UploadStatus.DONE

    def test_a_recent_running_job_is_left_alone(self):
        queued()
        worker.claim_next_job()
        assert worker.requeue_stale_jobs() == 0
        assert IngestJob.objects.get().state == JobState.RUNNING

    def test_a_job_that_keeps_dying_is_eventually_failed(self, settings):
        upload = queued()
        for _ in range(settings.SLA_JOB_MAX_ATTEMPTS):
            job = worker.claim_next_job()
            assert job is not None
            self.age(job)
            worker.requeue_stale_jobs()
        upload.refresh_from_db()
        assert (
            IngestJob.objects.get().state == JobState.FAILED
            and upload.status == UploadStatus.FAILED
        )
        assert worker.claim_next_job() is None


def test_an_upload_that_already_completed_is_not_processed_again():
    """Covers a worker dying after commit but before closing the job."""
    upload = queued()
    worker.run(once=True)
    IngestJob.objects.filter(upload=upload).update(state=JobState.QUEUED, locked_at=None)
    assert worker.run(once=True) == 1
    upload.refresh_from_db()
    assert (upload.events_stored, upload.duplicates_skipped) == (12, 0)  # original counters kept
    assert IngestJob.objects.get().state == JobState.DONE
    assert AuditRecord.objects.filter(action=actions.UPLOAD_COMPLETED).count() == 1


def test_a_replayed_ingest_of_the_same_file_is_idempotent():
    """Even if ingestion is run again directly, no event is stored twice."""
    from logs.ingest import ingest_stream

    upload = queued()
    worker.run(once=True)
    with storage.open_for_read(upload.stored_name) as handle:
        summary = ingest_stream(upload, handle)
    assert (summary.events_stored, summary.duplicates_skipped) == (0, 0)  # finished: a no-op
    assert Event.objects.filter(upload=upload).count() == 12
    upload.refresh_from_db()
    assert (upload.events_stored, upload.duplicates_skipped) == (12, 0)  # real counters kept


def test_reading_goes_through_the_storage_layer(monkeypatch):
    seen = []
    real = storage.open_for_read
    monkeypatch.setattr(storage, "open_for_read", lambda name: (seen.append(name), real(name))[1])
    upload = queued()
    worker.run(once=True)
    assert seen == [upload.stored_name]


class TestConcurrentRuns:
    def test_a_stale_second_run_does_not_overwrite_a_finished_ingest(self):
        from logs.ingest import ingest_stream

        upload = queued()
        stale_copy = Upload.objects.get(
            pk=upload.pk
        )  # still says "queued", as a late worker's would
        assert worker.run(once=True) == 1
        stored = Event.objects.filter(upload=upload).count()
        with storage.open_for_read(stale_copy.stored_name) as handle:
            summary = ingest_stream(stale_copy, handle)
        assert summary.events_stored == 0 and summary.duplicates_skipped == 0
        upload.refresh_from_db()
        assert (upload.status, upload.events_stored, upload.duplicates_skipped) == (
            UploadStatus.DONE,
            stored,
            0,
        )
        assert Event.objects.filter(upload=upload).count() == stored
