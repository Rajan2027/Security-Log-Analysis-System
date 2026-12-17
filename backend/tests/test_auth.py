import json
import time
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import LoginThrottle, Role, User
from audit import actions
from audit.models import AuditRecord

from .conftest import STRONG_PASSWORD, sign_in

LOGIN = "/api/v1/auth/login/"
ME = "/api/v1/auth/me/"
LOGOUT = "/api/v1/auth/logout/"

pytestmark = pytest.mark.django_db


def attempt(client, username, password):
    return client.post(LOGIN, {"username": username, "password": password})


def test_successful_login_returns_user_and_audits(client, make_user):
    user = make_user(Role.ANALYST, username="asha")
    response = attempt(client, "asha", STRONG_PASSWORD)
    assert response.status_code == 200
    assert response.json() == {
        "user": {"id": user.pk, "username": "asha", "email": "asha@example.org", "role": "analyst"}
    }
    record = AuditRecord.objects.get(action=actions.LOGIN_SUCCEEDED)
    assert record.actor_id == user.pk and record.actor_username == "asha"


def test_session_cookie_is_httponly_and_samesite(client, make_user):
    make_user(username="asha")
    cookie = attempt(client, "asha", STRONG_PASSWORD).cookies["sessionid"]
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Lax"


def test_passwords_are_stored_with_argon2(make_user):
    assert make_user().password.startswith("argon2$")


def test_login_is_case_insensitive_but_usernames_are_unique_case_insensitively(client, make_user):
    make_user(username="Asha")
    assert attempt(client, "asha", STRONG_PASSWORD).status_code == 200
    with pytest.raises(IntegrityError), transaction.atomic():
        make_user(username="ASHA", password=STRONG_PASSWORD)


def test_database_rejects_invalid_roles(make_user):
    with pytest.raises(IntegrityError), transaction.atomic():
        make_user(role="root")


def test_wrong_password_and_unknown_user_are_indistinguishable(client, make_user):
    make_user(username="asha")
    wrong = attempt(client, "asha", "not-the-password-123")
    unknown = attempt(client, "nobody-here", "not-the-password-123")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert wrong.json()["error"]["code"] == "invalid_credentials"


def test_failed_login_never_stores_the_submitted_name(client, make_user):
    make_user(username="asha")
    typed_in_wrong_box = "my-actual-Pa55phrase-typed-here"
    attempt(client, typed_in_wrong_box, "whatever-123456")
    dump = json.dumps(list(AuditRecord.objects.values()), default=str) + json.dumps(
        list(LoginThrottle.objects.values()), default=str
    )
    assert typed_in_wrong_box not in dump
    assert AuditRecord.objects.filter(action=actions.LOGIN_FAILED, actor_id=None).count() == 1


def test_failed_login_for_known_user_records_the_actor(client, make_user):
    user = make_user(username="asha")
    attempt(client, "asha", "wrong-password-123")
    record = AuditRecord.objects.get(action=actions.LOGIN_FAILED)
    assert record.actor_id == user.pk


@pytest.mark.parametrize("target", ["asha", "no-such-user"])
def test_lockout_after_repeated_failures_is_identical_for_known_and_unknown(
    client, make_user, target
):
    make_user(username="asha")
    statuses = [attempt(client, target, "wrong-password-123").status_code for _ in range(5)]
    assert statuses == [401, 401, 401, 401, 429]
    blocked = attempt(client, target, STRONG_PASSWORD)  # even the right password is refused
    assert blocked.status_code == 429
    assert int(blocked["Retry-After"]) > 0
    assert blocked.json()["error"]["code"] == "locked"
    assert AuditRecord.objects.filter(action=actions.ACCOUNT_LOCKED).count() == 1
    assert AuditRecord.objects.filter(action=actions.LOGIN_BLOCKED).count() == 1


def test_lockout_expires(client, make_user):
    make_user(username="asha")
    for _ in range(5):
        attempt(client, "asha", "wrong-password-123")
    LoginThrottle.objects.update(locked_until=timezone.now() - timedelta(seconds=1))
    assert attempt(client, "asha", STRONG_PASSWORD).status_code == 200


def test_success_resets_the_failure_counter(client, make_user):
    make_user(username="asha")
    for _ in range(3):
        attempt(client, "asha", "wrong-password-123")
    assert attempt(client, "asha", STRONG_PASSWORD).status_code == 200
    assert not LoginThrottle.objects.exists()  # both the per-address and the account counter
    assert [attempt(client, "asha", "wrong-password-123").status_code for _ in range(3)] == [
        401
    ] * 3


def test_stale_failures_do_not_accumulate(client, make_user):
    make_user(username="asha")
    for _ in range(4):
        attempt(client, "asha", "wrong-password-123")
    LoginThrottle.objects.update(updated_at=timezone.now() - timedelta(hours=1))
    assert attempt(client, "asha", "wrong-password-123").status_code == 401  # not locked


def test_login_endpoint_has_an_ip_rate_limit(client, make_user, monkeypatch):
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "login", "3/min")
    make_user(username="asha")
    codes = [attempt(client, f"user{i}", "wrong-password-123").status_code for i in range(4)]
    assert codes == [401, 401, 401, 429]
    assert attempt(client, "asha", STRONG_PASSWORD).json()["error"]["code"] == "rate_limited"


def test_login_requires_a_csrf_token(make_user):
    make_user(username="asha")
    strict = APIClient(enforce_csrf_checks=True)
    assert attempt(strict, "asha", STRONG_PASSWORD).status_code == 403  # login CSRF blocked
    strict.get("/api/v1/auth/csrf/")
    token = strict.cookies["csrftoken"].value
    ok = strict.post(
        LOGIN, {"username": "asha", "password": STRONG_PASSWORD}, HTTP_X_CSRFTOKEN=token
    )
    assert ok.status_code == 200


def test_login_rotates_the_session_key(client, make_user):
    make_user(username="asha")
    session = client.session
    session["pre"] = "x"
    session.save()
    before = client.session.session_key
    attempt(client, "asha", STRONG_PASSWORD)
    assert client.session.session_key != before


@pytest.mark.parametrize(
    "payload,field",
    [
        ({}, "username"),
        ({"username": "a"}, "password"),
        ({"username": "a", "password": "x" * 257}, "password"),
    ],
)
def test_login_validates_input_before_hashing(client, payload, field):
    response = client.post(LOGIN, payload)
    assert response.status_code == 400
    body = response.json()["error"]
    assert body["code"] == "validation_error" and field in body["fields"]


def test_anonymous_requests_get_401_with_a_standard_error_body(client):
    response = client.get(ME)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"
    assert "Session" in response["WWW-Authenticate"]


def test_me_returns_the_current_user(signed_in):
    client, user = signed_in(Role.VIEWER)
    assert client.get(ME).json()["user"]["role"] == "viewer"


def test_logout_ends_the_session_and_is_audited(signed_in):
    client, user = signed_in(Role.ANALYST)
    assert client.post(LOGOUT).status_code == 204
    assert client.get(ME).status_code == 401
    assert AuditRecord.objects.filter(action=actions.LOGOUT, actor_id=user.pk).count() == 1


def test_logout_requires_authentication_and_csrf(make_user):
    assert APIClient().post(LOGOUT).status_code == 401
    user = make_user()
    strict = sign_in(APIClient(enforce_csrf_checks=True), user)
    assert strict.post(LOGOUT).status_code == 403  # signed in but no CSRF token


def test_deactivated_users_lose_access_immediately(signed_in):
    client, user = signed_in(Role.ADMIN)
    assert client.get(ME).status_code == 200
    User.objects.filter(pk=user.pk).update(is_active=False)
    assert client.get(ME).status_code == 401


def test_sessions_have_an_absolute_lifetime(signed_in):
    client, _ = signed_in(Role.ANALYST)
    session = client.session
    session["login_at"] = int(time.time()) - 13 * 3600  # older than the 12 h default
    session.save()
    assert client.get(ME).status_code == 401


def test_sessions_without_a_login_time_are_rejected(make_user):
    client = APIClient()
    client.force_login(make_user())  # no login_at: not created through our login view
    assert client.get(ME).status_code == 401


def attempt_from(client, ip, username, password):
    return client.post(LOGIN, {"username": username, "password": password}, REMOTE_ADDR=ip)


def test_a_stranger_cannot_lock_the_real_user_out(client, make_user):
    make_user(username="asha")
    attacker = [attempt_from(client, "203.0.113.9", "asha", "wrong-password-123") for _ in range(5)]
    assert [r.status_code for r in attacker] == [401, 401, 401, 401, 429]
    assert attempt_from(client, "203.0.113.9", "asha", STRONG_PASSWORD).status_code == 429
    # The account owner, from another address, is unaffected.
    assert attempt_from(client, "198.51.100.7", "asha", STRONG_PASSWORD).status_code == 200


def test_guessing_spread_over_many_addresses_still_locks_the_account(client, make_user, settings):
    settings.SLA_LOGIN_MAX_FAILURES_ACCOUNT = 6
    make_user(username="asha")
    for index in range(5):  # each address stays below its own limit of 5
        assert (
            attempt_from(client, f"203.0.113.{index}", "asha", "wrong-password-123").status_code
            == 401
        )
    assert attempt_from(client, "203.0.113.50", "asha", "wrong-password-123").status_code == 429
    blocked = attempt_from(client, "198.51.100.7", "asha", STRONG_PASSWORD)
    assert blocked.status_code == 429 and blocked.json()["error"]["code"] == "locked"


def test_throttle_counters_use_a_cache_shared_by_all_workers():
    from importlib import import_module

    backend = import_module("config.settings.base").CACHES["default"]["BACKEND"]
    assert "locmem" not in backend and "dummy" not in backend
