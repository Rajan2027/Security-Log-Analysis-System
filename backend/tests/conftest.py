import time

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from accounts.models import Role, User

STRONG_PASSWORD = "correct-horse-battery-staple-91"


@pytest.fixture(autouse=True)
def _upload_dir(settings, tmp_path):
    """Every test gets its own private upload directory."""
    settings.SLA_UPLOAD_DIR = str(tmp_path / "uploads")


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()  # throttle counters live in the cache
    yield
    cache.clear()


@pytest.fixture
def make_user(db):
    counter = {"n": 0}

    def _make(role=Role.ANALYST, username=None, password=STRONG_PASSWORD, **extra):
        counter["n"] += 1
        name = username or f"{role}_{counter['n']}"
        return User.objects.create_user(name, f"{name}@example.org", password, role=role, **extra)

    return _make


def sign_in(client, user):
    """Authenticate a test client the way the login view does (including login_at)."""
    client.force_login(user)
    session = client.session
    session["login_at"] = int(time.time())
    session.save()
    return client


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def signed_in(make_user):
    def _signed_in(role):
        user = make_user(role)
        return sign_in(APIClient(), user), user

    return _signed_in
