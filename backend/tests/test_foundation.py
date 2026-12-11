"""M0 smoke and baseline-security tests. These verify configuration only;
no business features exist yet."""

import importlib
import sys

import pytest
from django.apps import apps
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ImproperlyConfigured, ValidationError
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView

PROD_ENV = {
    "SLA_SECRET_KEY": "x" * 60 + "-unique-random-value-for-tests",
    "SLA_ALLOWED_HOSTS": "sla.example.org, localhost",
    "SLA_CSRF_TRUSTED_ORIGINS": "https://sla.example.org",
}


def load_prod_settings(monkeypatch, env):
    for key in ("SLA_SECRET_KEY", "SLA_ALLOWED_HOSTS", "SLA_CSRF_TRUSTED_ORIGINS"):
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    sys.modules.pop("config.settings.prod", None)
    return importlib.import_module("config.settings.prod")


def test_liveness_returns_ok():
    response = APIClient().get("/api/v1/health/live/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_liveness_also_answers_head_requests():
    response = APIClient().head("/api/v1/health/live/")
    assert response.status_code == 200


def test_api_responses_carry_security_headers():
    headers = APIClient().get("/api/v1/health/live/").headers
    assert headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "same-origin"
    assert headers["Cache-Control"] == "no-store"
    assert "camera=()" in headers["Permissions-Policy"]


def test_views_are_denied_by_default():
    class Unconfigured(APIView):
        def get(self, request):  # pragma: no cover - must never run
            return None

    request = APIRequestFactory().get("/anything")
    response = Unconfigured.as_view()(request)
    assert response.status_code in (401, 403)


def test_argon2_is_the_only_password_hasher():
    assert settings.PASSWORD_HASHERS == ["django.contrib.auth.hashers.Argon2PasswordHasher"]


@pytest.mark.parametrize("password", ["short1", "password1234", "123456789012"])
def test_weak_passwords_are_rejected(password):
    with pytest.raises(ValidationError):
        validate_password(password)


def test_strong_passphrase_is_accepted():
    validate_password("correct-horse-battery-staple-91")


def test_admin_site_is_not_installed():
    assert not apps.is_installed("django.contrib.admin")


def test_only_json_is_rendered_and_parsed():
    rest = settings.REST_FRAMEWORK
    assert rest["DEFAULT_RENDERER_CLASSES"] == ["rest_framework.renderers.JSONRenderer"]
    assert rest["DEFAULT_PARSER_CLASSES"] == ["rest_framework.parsers.JSONParser"]


def test_prod_refuses_to_start_without_secret_key(monkeypatch):
    env = {k: v for k, v in PROD_ENV.items() if k != "SLA_SECRET_KEY"}
    with pytest.raises(ImproperlyConfigured):
        load_prod_settings(monkeypatch, env)


def test_prod_refuses_dev_style_secret_key(monkeypatch):
    env = dict(PROD_ENV, SLA_SECRET_KEY="dev-only-insecure-key-do-not-use-in-production" * 2)
    with pytest.raises(ImproperlyConfigured):
        load_prod_settings(monkeypatch, env)


def test_prod_refuses_to_start_without_allowed_hosts(monkeypatch):
    env = {k: v for k, v in PROD_ENV.items() if k != "SLA_ALLOWED_HOSTS"}
    with pytest.raises(ImproperlyConfigured):
        load_prod_settings(monkeypatch, env)


def test_prod_settings_are_hardened(monkeypatch):
    prod = load_prod_settings(monkeypatch, PROD_ENV)
    assert prod.DEBUG is False
    assert prod.SESSION_COOKIE_SECURE is True
    assert prod.CSRF_COOKIE_SECURE is True
    assert prod.SECURE_SSL_REDIRECT is True
    assert prod.SECURE_HSTS_SECONDS >= 31536000
    assert prod.ALLOWED_HOSTS == ["sla.example.org", "localhost"]
    assert prod.CSRF_TRUSTED_ORIGINS == ["https://sla.example.org"]
