from datetime import timedelta

import pytest
from django.db import DatabaseError, connection, transaction
from django.test import RequestFactory
from django.utils import timezone

from accounts.models import Role
from audit import actions
from audit.models import AuditImmutableError, AuditRecord
from audit.services import record
from core.net import client_ip

pytestmark = pytest.mark.django_db
postgres_only = pytest.mark.skipif(
    connection.vendor != "postgresql", reason="needs a real PostgreSQL database"
)


def request_with(**meta):
    request = RequestFactory().get("/", **meta)
    request.user = type("Anon", (), {"is_authenticated": False})()
    return request


def test_record_stores_the_expected_fields(make_user):
    user = make_user(username="vikram")
    rec = record(
        actions.LOGOUT, actor=user, object_type="user", object_id="7",
        request=request_with(HTTP_USER_AGENT="TestAgent/1.0", REMOTE_ADDR="10.1.2.3"),
        details={"note": "hello"},
    )  # fmt: skip
    rec.refresh_from_db()
    assert (rec.actor_id, rec.actor_username) == (user.pk, "vikram")
    assert (rec.ip, rec.user_agent, rec.details) == ("10.1.2.3", "TestAgent/1.0", {"note": "hello"})


def test_control_characters_cannot_break_or_forge_audit_rows():
    rec = record(
        actions.LOGOUT,
        request=request_with(HTTP_USER_AGENT="evil\x00agent\r\nFORGED"),
        details={"note": "a\x00b"},
    )
    rec.refresh_from_db()
    assert "\x00" not in rec.user_agent and "\n" not in rec.user_agent
    assert rec.details == {"note": "ab"}


def test_secret_like_detail_keys_are_dropped():
    rec = record(actions.LOGOUT, details={"password": "x", "Session_Key": "y", "reason": "ok"})
    assert rec.details == {"reason": "ok"}


def test_audit_records_cannot_be_changed_or_deleted_through_the_orm():
    rec = record(actions.LOGOUT)
    rec.action = "tampered"
    with pytest.raises(AuditImmutableError):
        rec.save()
    with pytest.raises(AuditImmutableError):
        rec.delete()
    with pytest.raises(AuditImmutableError):
        AuditRecord.objects.update(action="x")
    with pytest.raises(AuditImmutableError):
        AuditRecord.objects.all().delete()
    assert AuditRecord.objects.get(pk=rec.pk).action == actions.LOGOUT


@postgres_only
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE audit_records SET action = 'tampered'",
        "DELETE FROM audit_records",
        "TRUNCATE audit_records",
    ],
)
def test_database_trigger_blocks_raw_sql_tampering_even_for_the_owner(statement):
    record(actions.LOGOUT)
    with pytest.raises(DatabaseError, match="append-only"), transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(statement)


def test_client_ip_ignores_forwarded_header_without_trusted_proxies(settings):
    settings.SLA_PROXY_COUNT = 0
    request = RequestFactory().get("/", REMOTE_ADDR="10.0.0.9", HTTP_X_FORWARDED_FOR="6.6.6.6")
    assert client_ip(request) == "10.0.0.9"


@pytest.mark.parametrize(
    "proxies,xff,expected",
    [
        (1, "198.51.100.7", "198.51.100.7"),
        (1, "6.6.6.6, 198.51.100.7", "198.51.100.7"),  # client-prepended value is ignored
        (2, "203.0.113.5, 10.9.9.9", "203.0.113.5"),
        (1, "not-an-ip", "10.0.0.9"),
        (1, "", "10.0.0.9"),
    ],
)
def test_client_ip_with_trusted_proxies(settings, proxies, xff, expected):
    settings.SLA_PROXY_COUNT = proxies
    request = RequestFactory().get("/", REMOTE_ADDR="10.0.0.9", HTTP_X_FORWARDED_FOR=xff)
    assert client_ip(request) == expected


def test_audit_list_filters_and_paginates(signed_in):
    client, admin = signed_in(Role.ADMIN)
    record(actions.LOGOUT, actor=admin)
    old = record(actions.LOGIN_FAILED)
    AuditRecord.objects.filter(pk=old.pk)  # (queryset is read-only; timestamps set at creation)
    body = client.get("/api/v1/audit/", {"action": actions.LOGOUT}).json()
    assert body["count"] == 1 and body["results"][0]["action"] == actions.LOGOUT
    assert client.get("/api/v1/audit/", {"actor": admin.username.upper()}).json()["count"] >= 1
    future = (timezone.now() + timedelta(days=1)).isoformat()
    assert client.get("/api/v1/audit/", {"from": future}).json()["count"] == 0
    assert client.get("/api/v1/audit/", {"to": future}).json()["count"] >= 1


def test_audit_list_rejects_bad_dates_and_caps_page_size(signed_in):
    client, _ = signed_in(Role.ADMIN)
    bad = client.get("/api/v1/audit/", {"from": "not-a-date"})
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "validation_error"
    capped = client.get("/api/v1/audit/", {"page_size": 100000}).json()
    assert capped["page_size"] == 100
