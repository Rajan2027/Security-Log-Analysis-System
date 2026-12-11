"""Parse -> store pipeline on a real database (PostgreSQL when SLA_DB_HOST is set)."""

import io

import pytest
from django.db import IntegrityError, connection, transaction

from logs import ingest as ingest_module
from logs.models import Event, ParseFailure, Severity, Upload, UploadStatus

from .factories import fixture_bytes, ingest, ingest_fixture, make_source, make_upload

pytestmark = pytest.mark.django_db


def type_counts(upload):
    counts = {}
    for t in Event.objects.filter(upload=upload).values_list("event_type", flat=True):
        counts[t] = counts.get(t, 0) + 1
    return counts


def assert_balanced(upload):
    """lines_read must equal stored + duplicates + failed (nothing is silently dropped)."""
    assert (
        upload.lines_read == upload.events_stored + upload.duplicates_skipped + upload.lines_failed
    )


class TestFixtures:
    def test_clean_log(self):
        upload, summary = ingest_fixture("clean.log")
        assert (upload.status, upload.lines_read, upload.events_stored, upload.lines_failed) == (
            UploadStatus.DONE, 12, 12, 0,
        )  # fmt: skip
        assert type_counts(upload) == {
            "auth.login_success": 2, "session.opened": 4, "session.closed": 4,
            "privilege.sudo_command": 1, "connection.closed": 1,
        }  # fmt: skip
        assert upload.started_at and upload.finished_at
        assert_balanced(upload)

    def test_bruteforce_log_attributes_every_event_to_the_attacker(self):
        upload, _ = ingest_fixture("bruteforce.log")
        assert type_counts(upload) == {
            "auth.failed_password": 15, "auth.invalid_user": 3, "connection.closed": 1,
        }  # fmt: skip
        assert set(Event.objects.values_list("source_ip", flat=True)) == {"203.0.113.50"}
        assert Event.objects.filter(severity=Severity.LOW).count() == 18

    def test_spray_log_has_eight_distinct_usernames_from_one_address(self):
        ingest_fixture("spray.log")
        assert set(Event.objects.values_list("source_ip", flat=True)) == {"203.0.113.77"}
        assert Event.objects.values("username").distinct().count() == 8

    def test_success_after_failures_log(self):
        upload, _ = ingest_fixture("success_after_failures.log")
        assert type_counts(upload) == {
            "auth.failed_password": 6, "auth.login_success": 1, "session.opened": 1,
        }  # fmt: skip
        times = list(Event.objects.order_by("event_time").values_list("event_type", flat=True))
        assert times.index("auth.login_success") > max(
            i for i, t in enumerate(times) if t == "auth.failed_password"
        )

    def test_mixed_log_event_types(self):
        upload, _ = ingest_fixture("mixed.log")
        assert type_counts(upload) == {
            "log.unclassified": 2, "log.repeated_message": 1, "privilege.sudo_auth_failure": 1,
            "privilege.sudo_denied": 1, "auth.pam_failure": 1, "connection.disconnected": 1,
            "connection.disconnect_received": 1, "auth.failed_publickey": 1,
        }  # fmt: skip

    def test_iso_log(self):
        upload, _ = ingest_fixture("iso.log", year=None)
        assert upload.events_stored == 4
        event = Event.objects.get(source_ip="2001:db8::5")
        assert event.username == "guest"
        assert Event.objects.filter(process="sshd-session").count() == 1

    def test_year_rollover_is_applied_and_reported(self):
        upload, summary = ingest_fixture("rollover.log")
        assert (upload.year_rollovers, summary.year_rollovers) == (1, 1)
        years = list(Event.objects.order_by("line_no").values_list("event_time__year", flat=True))
        assert years == [2026, 2026, 2027, 2027]

    def test_dst_flags_are_stored(self):
        ingest_fixture("dst_new_york.log", tz="America/New_York")
        flags = list(Event.objects.order_by("line_no").values_list("attributes", flat=True))
        assert flags[0]["timestamp_dst_issue"] == "nonexistent"
        assert "timestamp_dst_issue" not in flags[1]
        assert flags[2]["timestamp_dst_issue"] == "ambiguous"

    def test_forged_log_attributes_events_to_the_real_address(self):  # AC-ING-08
        upload, _ = ingest_fixture("forged.log")
        assert (upload.events_stored, upload.lines_failed) == (6, 0)
        by_line = {e.line_no: e for e in Event.objects.all()}
        assert by_line[1].source_ip == "203.0.113.9" and "10.0.0.1" in by_line[1].username
        assert by_line[3].source_ip == "203.0.113.9"
        assert by_line[5].attributes["target_user"] == "root"
        assert (
            by_line[6].username == '=HYPERLINK("http://x")'
        )  # stored verbatim; export neutralises


class TestMalformed:
    def test_malformed_log_records_every_failure_with_a_reason(self):
        upload, summary = ingest_fixture("malformed.log")
        assert (upload.lines_blank, upload.lines_read) == (2, 9)
        assert (upload.events_stored, upload.lines_failed) == (1, 8)
        assert dict(summary.failure_reasons) == {"unrecognized_envelope": 4, "invalid_timestamp": 4}
        stored = {f.line_no: f.reason for f in ParseFailure.objects.filter(upload=upload)}
        assert stored[1] == "unrecognized_envelope" and stored[4] == "invalid_timestamp"
        assert_balanced(upload)

    def test_failure_storage_is_capped_but_counting_is_not(self):
        data = b"garbage line\n" * 1500
        upload, summary = ingest(data)
        assert upload.lines_failed == 1500
        assert ParseFailure.objects.filter(upload=upload).count() == 1000
        assert upload.failures_capped is True and summary.failures_capped is True
        assert_balanced(upload)

    def test_empty_file(self):
        upload, summary = ingest(b"")
        assert (upload.status, upload.lines_read, upload.events_stored) == (UploadStatus.DONE, 0, 0)


class TestHostileBytes:
    def test_control_characters_nul_and_separators_are_neutralised_and_do_not_split_lines(self):
        data = (
            b"Dec  4 10:00:00 web01 sshd[7]: Failed password for invalid user ev\x00il\x1b[31m from 203.0.113.9 port 1 ssh2\n"
            b"Dec  4 10:00:01 web01 sshd[7]: Failed password for invalid user a\xc2\x85b\xe2\x80\xa8c\xe2\x80\xaed from 203.0.113.9 port 2 ssh2\r\n"
            b"Dec  4 10:00:02 web01 sshd[7]: Failed password for invalid user bad\xff\xfebytes from 203.0.113.9 port 3 ssh2\n"
        )
        upload, _ = ingest(data)
        assert (upload.lines_read, upload.events_stored) == (3, 3)  # NEL / LS did not split lines
        for event in Event.objects.all():
            for text in (event.raw_line, event.message, event.username):
                assert all(ord(c) >= 0x20 or c == "\t" for c in text)
                assert not any(0x7F <= ord(c) <= 0x9F for c in text)
        first = Event.objects.get(line_no=1)
        assert first.username == "ev\\x00il\\x1b[31m" and "\\x00" in first.raw_line
        assert "\\u202e" in Event.objects.get(line_no=2).raw_line
        assert "\\xff\\xfe" in Event.objects.get(line_no=3).username

    def test_crlf_files_give_the_same_result_as_lf_files(self):
        lf = fixture_bytes("bruteforce.log")
        a, _ = ingest(lf, source=make_source("lf"))
        b, _ = ingest(lf.replace(b"\n", b"\r\n"), source=make_source("crlf"))
        assert (a.events_stored, a.lines_failed) == (b.events_stored, b.lines_failed)
        assert type_counts(a) == type_counts(b)
        crlf_events = Event.objects.filter(upload=b)
        assert set(crlf_events.values_list("source_ip", flat=True)) == {"203.0.113.50"}
        assert not any(r.endswith("\\x0d") for r in crlf_events.values_list("raw_line", flat=True))

    def test_overlong_lines_are_truncated_flagged_and_still_parsed(self):
        valid = b"Dec  4 10:00:00 web01 sshd[7]: Failed password for invalid user " + b"A" * 9000
        upload, summary = ingest(b"x" * 20000 + b"\n" + valid + b" from 203.0.113.9 port 1 ssh2\n")
        assert summary.truncated_lines == 2 and upload.lines_failed == 1
        event = Event.objects.get()
        assert event.raw_truncated is True and len(event.raw_line) == 8192
        assert event.event_type == "auth.failed_password"
        assert (
            event.attributes.get("fields_not_extracted") is True
        )  # tail was cut off, flagged not hidden


class TestDeduplication:
    def test_identical_lines_in_one_second_are_all_kept(self):  # AC-ING-07
        upload, _ = ingest_fixture("burst_identical.log")
        assert upload.events_stored == 10 and upload.duplicates_skipped == 0
        hashes = set(Event.objects.values_list("dedup_hash", flat=True))
        assert len(hashes) == 10
        same = Event.objects.filter(raw_line__contains="port 40000 ssh2")
        assert same.count() == 8

    def test_reuploading_the_same_content_adds_nothing(self):  # AC-ING-04
        source = make_source("once")
        first, _ = ingest_fixture("burst_identical.log", source=source)
        second, _ = ingest_fixture("burst_identical.log", source=source)
        assert (second.events_stored, second.duplicates_skipped) == (0, 10)
        assert Event.objects.filter(source=source).count() == 10
        assert_balanced(second)

    def test_same_content_in_a_different_source_is_kept(self):
        ingest_fixture("clean.log", source=make_source("a"))
        upload, _ = ingest_fixture("clean.log", source=make_source("b"))
        assert upload.events_stored == 12 and Event.objects.count() == 24

    def test_partially_overlapping_batches_are_counted_correctly(self):
        source = make_source("batches")
        data = fixture_bytes("bruteforce.log")
        ingest(data, source=source, batch_size=4)
        upload, _ = ingest(data, source=source, batch_size=5)
        assert (upload.events_stored, upload.duplicates_skipped) == (0, 19)


class TestAtomicity:
    def test_failure_midway_leaves_nothing_behind(self, monkeypatch):
        real_flush = ingest_module._flush
        calls = {"n": 0}

        def flaky(batch, source_id, summary):
            calls["n"] += 1
            if calls["n"] == 2:
                raise RuntimeError("disk full")
            return real_flush(batch, source_id, summary)

        monkeypatch.setattr(ingest_module, "_flush", flaky)
        upload = make_upload(data=fixture_bytes("bruteforce.log"))
        with pytest.raises(RuntimeError):
            ingest_module.ingest_stream(
                upload, io.BytesIO(fixture_bytes("bruteforce.log")), batch_size=5
            )
        assert Event.objects.count() == 0 and ParseFailure.objects.count() == 0
        assert Upload.objects.get(pk=upload.pk).status == UploadStatus.QUEUED

    def test_unknown_timezone_is_rejected_before_anything_is_stored(self):
        upload = make_upload(data=b"x", tz="Not/AZone")
        with pytest.raises(Exception):  # noqa: B017
            ingest_module.ingest_stream(upload, io.BytesIO(fixture_bytes("clean.log")))
        assert Event.objects.count() == 0


class TestModelConstraints:
    def _event(self, **overrides):
        upload = make_upload()
        fields = dict(
            upload=upload, source=upload.source, line_no=1, event_time="2026-12-04T00:00:00Z",
            category="x", event_type="x", severity="info", message="m", raw_line="r", dedup_hash="h",
        )  # fmt: skip
        fields.update(overrides)
        return Event(**fields)

    def test_duplicate_hash_in_one_source_is_rejected(self):
        first = self._event()
        first.save()
        with pytest.raises(IntegrityError), transaction.atomic():
            Event(
                **{**{f.name: getattr(first, f.name) for f in Event._meta.fields if f.name != "id"}}
            ).save()

    @pytest.mark.parametrize(
        "overrides", [{"severity": "catastrophic"}, {"port": 70000}, {"port": -1}]
    )
    def test_database_rejects_invalid_values(self, overrides):
        with pytest.raises(IntegrityError), transaction.atomic():
            self._event(**overrides).save()

    @pytest.mark.skipif(connection.vendor != "postgresql", reason="needs PostgreSQL")
    def test_addresses_are_stored_as_inet(self):
        self._event(source_ip="2001:db8::5").save()
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_typeof(source_ip)::text FROM logs_event")
            assert cursor.fetchone()[0] == "inet"
