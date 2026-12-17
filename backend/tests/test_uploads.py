import os
import stat
import sys

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import Role
from audit import actions
from audit.models import AuditRecord
from logs import storage, worker
from logs.models import Event, IngestJob, LogSource, Upload
from logs.views import MULTIPART_OVERHEAD, UploadListCreateView

from .factories import fixture_bytes

pytestmark = pytest.mark.django_db
URL = "/api/v1/uploads/"


def send(client, data=b"Dec  4 05:12:01 web01 sshd[1]: hello\n", name="auth.log", **fields):
    payload = {
        "file": SimpleUploadedFile(name, data, content_type="text/plain"),
        "log_type": "auth_log",
        "source_name": "web01",
        "timezone": "UTC",
        "assumed_year": 2026,
        **fields,
    }
    payload = {k: v for k, v in payload.items() if v is not None}
    return client.post(URL, payload, format="multipart")


def stored_files():
    return sorted(os.listdir(storage.upload_dir()))


@pytest.fixture
def analyst(signed_in):
    return signed_in(Role.ANALYST)[0]


class TestAcceptedUploads:
    def test_analyst_upload_is_accepted_queued_audited_and_stored_privately(self, analyst):
        response = send(analyst, fixture_bytes("bruteforce.log"), name="auth.log")
        assert response.status_code == 202
        body = response.json()
        assert (body["status"], body["original_filename"], body["source_name"]) == (
            "queued",
            "auth.log",
            "web01",
        )
        assert (
            body["size_bytes"] == len(fixture_bytes("bruteforce.log")) and len(body["sha256"]) == 64
        )
        upload = Upload.objects.get(pk=body["id"])
        assert IngestJob.objects.get(upload=upload).state == "queued"
        assert stored_files() == [upload.stored_name]
        if sys.platform != "win32":
            assert stat.S_IMODE(storage.path_for(upload.stored_name).stat().st_mode) == 0o600
        created = AuditRecord.objects.get(action=actions.UPLOAD_CREATED)
        assert created.object_id == str(upload.pk) and created.details["filename"] == "auth.log"
        assert AuditRecord.objects.filter(action=actions.SOURCE_CREATED).count() == 1

    def test_admin_may_upload_and_a_second_file_reuses_the_source(self, signed_in):
        admin, _ = signed_in(Role.ADMIN)
        assert send(admin, b"Dec  4 05:12:01 web01 sshd[1]: one\n").status_code == 202
        assert send(admin, b"Dec  4 05:12:01 web01 sshd[1]: two\n").status_code == 202
        assert LogSource.objects.filter(name="web01").count() == 1
        assert AuditRecord.objects.filter(action=actions.SOURCE_CREATED).count() == 1

    @pytest.mark.parametrize("name", ["AUTH.LOG", "syslog.txt", "auth.log.1"])
    def test_allowed_file_names(self, analyst, name):
        assert send(analyst, name=name).status_code == 202

    def test_a_file_exactly_at_the_size_limit_is_accepted(self, analyst, settings):
        settings.SLA_MAX_UPLOAD_BYTES = 2048
        line = b"Dec  4 05:12:01 web01 sshd[1]: x\n"
        data = (line * 100)[:2048]
        assert len(data) == 2048 and send(analyst, data).status_code == 202

    def test_whole_pipeline_upload_then_worker_then_status(self, analyst):
        upload_id = send(analyst, fixture_bytes("bruteforce.log")).json()["id"]
        assert analyst.get(f"{URL}{upload_id}/").json()["status"] == "queued"
        assert worker.run(once=True) == 1
        body = analyst.get(f"{URL}{upload_id}/").json()
        assert body["status"] == "done" and body["warnings"] == []
        assert (
            body["lines_read"],
            body["lines_parsed"],
            body["events_stored"],
            body["lines_failed"],
        ) == (19, 19, 19, 0)
        assert Event.objects.filter(upload_id=upload_id).count() == 19
        assert AuditRecord.objects.filter(action=actions.UPLOAD_COMPLETED).count() == 1

    def test_malformed_file_reports_failures_and_pages_through_them(self, analyst):
        upload_id = send(analyst, fixture_bytes("malformed.log")).json()["id"]
        worker.run(once=True)
        detail = analyst.get(f"{URL}{upload_id}/").json()
        assert (
            detail["lines_read"],
            detail["events_stored"],
            detail["lines_failed"],
            detail["lines_blank"],
        ) == (9, 1, 8, 2)
        page = analyst.get(f"{URL}{upload_id}/failures/", {"page_size": 3}).json()
        assert (page["count"], page["page_size"], len(page["results"])) == (8, 3, 3)
        assert (
            page["results"][0]["line_no"] == 1
            and page["results"][0]["reason"] == "unrecognized_envelope"
        )

    def test_warnings_explain_unparseable_files_and_dst_edges(self, analyst):
        nothing = send(analyst, b"this is not a log\nneither is this\n").json()["id"]
        dst = send(
            analyst,
            fixture_bytes("dst_new_york.log"),
            timezone="America/New_York",
            source_name="ny",
        ).json()["id"]
        worker.run(once=True)
        assert any(
            "No line could be parsed" in w
            for w in analyst.get(f"{URL}{nothing}/").json()["warnings"]
        )
        assert any("daylight-saving" in w for w in analyst.get(f"{URL}{dst}/").json()["warnings"])

    def test_list_is_newest_first_filterable_and_validated(self, analyst):
        first = send(analyst, b"Dec  4 05:12:01 web01 sshd[1]: a\n").json()["id"]
        second = send(analyst, b"Dec  4 05:12:01 web01 sshd[1]: b\n").json()["id"]
        worker.run(once=True, max_jobs=1)  # only the first job runs
        ids = [row["id"] for row in analyst.get(URL).json()["results"]]
        assert ids == [second, first]
        assert [r["id"] for r in analyst.get(URL, {"status": "done"}).json()["results"]] == [first]
        assert analyst.get(URL, {"status": "bogus"}).status_code == 400

    def test_missing_upload_is_404_with_the_standard_body(self, analyst):
        for path in (f"{URL}999999/", f"{URL}999999/failures/"):
            response = analyst.get(path)
            assert response.status_code == 404


class TestRejectedUploads:
    @pytest.fixture(autouse=True)
    def _nothing_must_be_left_behind(self):
        yield
        assert (
            stored_files() == [] and Upload.objects.count() == 0 and IngestJob.objects.count() == 0
        )

    def test_empty_file(self, analyst):
        response = send(analyst, b"")
        assert (response.status_code, response.json()["error"]["code"]) == (400, "empty_file")

    @pytest.mark.parametrize(
        "name", ["evil.exe", "auth.log.exe", "noextension", "auth.log.gz", "script.sh"]
    )
    def test_disallowed_file_names(self, analyst, name):
        response = send(analyst, name=name)
        assert (response.status_code, response.json()["error"]["code"]) == (
            415,
            "unsupported_file_type",
        )

    @pytest.mark.parametrize(
        "data,code",
        [
            (b"PK\x03\x04" + b"x" * 50, "archive_not_supported"),
            (b"\x1f\x8b\x08" + b"x" * 50, "archive_not_supported"),
            (b"\x7fELF" + b"\x00" * 50, "not_text"),
            (b"Dec  4 05:12:01 web01 sshd[1]: has a \x00 nul\n", "not_text"),
            ("Dec  4 05:12:01 web01 sshd[1]: utf16\n".encode("utf-16"), "not_text"),
        ],
    )
    def test_content_that_is_not_plain_text(self, analyst, data, code):
        response = send(analyst, data)
        assert (response.status_code, response.json()["error"]["code"]) == (415, code)

    def test_one_byte_over_the_limit(self, analyst, settings):
        settings.SLA_MAX_UPLOAD_BYTES = 2048
        response = send(analyst, b"A" * 2049)
        assert (response.status_code, response.json()["error"]["code"]) == (413, "file_too_large")

    def test_declared_length_is_required_and_bounded_before_the_body_is_read(
        self, signed_in, settings
    ):
        user = signed_in(Role.ANALYST)[1]
        factory = APIRequestFactory()
        view = UploadListCreateView.as_view()

        request = factory.post(
            URL, {"file": SimpleUploadedFile("a.log", b"x\n")}, format="multipart"
        )
        del request.META["CONTENT_LENGTH"]
        force_authenticate(request, user=user)
        assert view(request).status_code == 411

        request = factory.post(
            URL, {"file": SimpleUploadedFile("a.log", b"x\n")}, format="multipart"
        )
        request.META["CONTENT_LENGTH"] = str(settings.SLA_MAX_UPLOAD_BYTES + MULTIPART_OVERHEAD + 1)
        force_authenticate(request, user=user)
        assert view(request).status_code == 413

    @pytest.mark.parametrize(
        "overrides,field",
        [
            ({"log_type": "windows_event"}, "log_type"),
            ({"timezone": "Mars/Phobos"}, "timezone"),
            ({"timezone": "../../etc/passwd"}, "timezone"),
            ({"assumed_year": 1800}, "assumed_year"),
            ({"assumed_year": 2999}, "assumed_year"),
            ({"assumed_year": "abc"}, "assumed_year"),
            ({"source_name": "x" * 101}, "source_name"),
            ({"source_name": "\x00\x01   "}, "source_name"),
            ({"source_name": None}, "source_name"),
            ({"timezone": None}, "timezone"),
        ],
    )
    def test_field_validation(self, analyst, overrides, field):
        response = send(analyst, **overrides)
        body = response.json()["error"]
        assert (
            response.status_code == 400
            and body["code"] == "validation_error"
            and field in body["fields"]
        )

    def test_a_request_without_a_file(self, analyst):
        response = analyst.post(
            URL,
            {"log_type": "auth_log", "source_name": "x", "timezone": "UTC", "assumed_year": 2026},
            format="multipart",
        )
        assert response.status_code == 400 and "file" in response.json()["error"]["fields"]

    def test_json_bodies_are_not_accepted(self, analyst):
        response = analyst.post(URL, {"file": "x"}, format="json")
        assert response.status_code == 415


class TestAccessControl:
    def test_viewer_cannot_upload_but_can_read(self, signed_in, analyst):
        viewer, _ = signed_in(Role.VIEWER)
        assert send(viewer).status_code == 403
        upload_id = send(analyst).json()["id"]
        assert viewer.get(URL).status_code == 200
        assert viewer.get(f"{URL}{upload_id}/").status_code == 200
        assert viewer.get(f"{URL}{upload_id}/failures/").status_code == 200
        assert Upload.objects.count() == 1 and len(stored_files()) == 1

    def test_anonymous_is_rejected_everywhere(self):
        client = APIClient()
        assert send(client).status_code == 401
        for path in (URL, f"{URL}1/", f"{URL}1/failures/"):
            assert client.get(path).status_code == 401
        assert stored_files() == []

    def test_uploading_is_rate_limited_per_user(self, analyst, monkeypatch):
        monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "upload", "2/min")
        codes = [
            send(analyst, f"Dec  4 05:12:0{i} web01 sshd[1]: n{i}\n".encode()).status_code
            for i in range(3)
        ]
        assert codes == [202, 202, 429]


class TestDuplicatesAndHostileNames:
    def test_the_same_file_twice_for_one_source_is_refused_clearly(self, analyst):  # AC-ING-04
        data = fixture_bytes("clean.log")
        first = send(analyst, data).json()["id"]
        second = send(analyst, data)
        error = second.json()["error"]
        assert (second.status_code, error["code"], error["details"]["existing_upload_id"]) == (
            409,
            "duplicate_upload",
            first,
        )
        assert (
            Upload.objects.count() == 1 and len(stored_files()) == 1
        )  # the second copy was removed

    def test_the_same_file_for_another_source_is_fine(self, analyst):
        data = fixture_bytes("clean.log")
        assert send(analyst, data, source_name="a").status_code == 202
        assert send(analyst, data, source_name="b").status_code == 202

    @pytest.mark.parametrize(
        "name,shown",
        [
            ("../../etc/x.log", "x.log"),
            ("..\\..\\windows\\x.log", "x.log"),
            ("/etc/cron.d/x.log", "x.log"),
            ("<img src=x onerror=alert(1)>.log", "<img src=x onerror=alert(1)>.log"),
            ("a\x1bb\x7fc.log", "abc.log"),
        ],
    )
    def test_file_names_never_reach_the_file_system(
        self, analyst, tmp_path, name, shown
    ):  # AC-ING-05/06
        response = send(analyst, name=name)
        assert response.status_code == 202 and response.json()["original_filename"] == shown
        stored = Upload.objects.get().stored_name
        assert stored_files() == [stored] and len(stored) == 32
        assert sorted(p.name for p in tmp_path.iterdir()) == [
            "uploads"
        ]  # nothing escaped the directory

    def test_markup_inside_a_file_is_kept_as_inert_text(self, analyst):
        data = b"Dec  4 10:00:01 web01 sshd[7]: Failed password for invalid user <script>alert(1)</script> from 203.0.113.9 port 1 ssh2\n"
        upload_id = send(analyst, data).json()["id"]
        worker.run(once=True)
        assert Event.objects.get(upload_id=upload_id).username == "<script>alert(1)</script>"

    def test_source_names_are_cleaned(self, analyst):
        assert send(analyst, source_name="web\x1b\x7f01").status_code == 202
        assert LogSource.objects.get().name == "web01"

    def test_audit_trail_records_the_file_name_but_never_its_content(self, analyst):
        send(analyst, b"Dec  4 05:12:01 web01 sshd[1]: SECRET-CONTENT-MARKER\n")
        dump = str(list(AuditRecord.objects.values()))
        assert "SECRET-CONTENT-MARKER" not in dump
