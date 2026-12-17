"""Role x endpoint matrix (docs/06_SECURITY/ACCESS_CONTROL_MATRIX.md). Every API route
must appear here or in the explicit public allow-list, so a new unprotected view
cannot slip in unnoticed."""

import pytest
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APIClient

from accounts.models import Role
from accounts.permissions import IsAdmin, IsAnyRole

from .conftest import sign_in

ALL = {Role.ADMIN, Role.ANALYST, Role.VIEWER}
# (method, path): roles allowed. Anonymous is always denied (401).
WRITERS = {Role.ADMIN, Role.ANALYST}
MATRIX = {
    ("GET", "/api/v1/auth/me/"): ALL,
    ("POST", "/api/v1/auth/logout/"): ALL,
    ("GET", "/api/v1/audit/"): {Role.ADMIN},
    ("GET", "/api/v1/uploads/"): ALL,
    ("POST", "/api/v1/uploads/"): WRITERS,
    ("GET", "/api/v1/uploads/<int:pk>/"): ALL,
    ("GET", "/api/v1/uploads/<int:pk>/failures/"): ALL,
    ("GET", "/api/v1/events/"): ALL,
    ("GET", "/api/v1/events/facets/"): ALL,
    ("GET", "/api/v1/events/<int:pk>/"): ALL,
}
PUBLIC_ROUTES = {"api/v1/health/live/", "api/v1/auth/csrf/", "api/v1/auth/login/"}

pytestmark = pytest.mark.django_db


def concrete(path, upload):
    return path.replace("<int:pk>", str(upload.pk))


@pytest.fixture
def upload(db):
    from .factories import make_queued_upload

    return make_queued_upload(b"Dec  4 05:12:01 web01 sshd[1]: x\n")


@pytest.mark.parametrize("method,path", sorted(MATRIX))
def test_anonymous_is_always_rejected(method, path, upload):
    assert APIClient().generic(method, concrete(path, upload)).status_code == 401


@pytest.mark.parametrize("role", [Role.ADMIN, Role.ANALYST, Role.VIEWER])
@pytest.mark.parametrize("method,path", sorted(MATRIX))
def test_role_matrix(make_user, method, path, role, upload):
    client = sign_in(APIClient(), make_user(role))
    response = client.generic(method, concrete(path, upload))
    if role in MATRIX[(method, path)]:
        # Allowed roles must get past authorisation; a POST without a body may still be a 400.
        assert response.status_code not in (401, 403) and response.status_code < 500
    else:
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "permission_denied"


def iter_routes(patterns, prefix=""):
    for p in patterns:
        if isinstance(p, URLResolver):
            yield from iter_routes(p.url_patterns, prefix + str(p.pattern))
        elif isinstance(p, URLPattern):
            yield prefix + str(p.pattern), p.callback


def test_every_api_route_is_covered_by_the_matrix_or_the_public_list():
    routes = {route: cb for route, cb in iter_routes(get_resolver().url_patterns)}
    assert routes, "no routes found"
    covered = {path.removeprefix("/") for _, path in MATRIX} | PUBLIC_ROUTES
    uncovered = set(routes) - covered
    assert not uncovered, f"Routes missing from the access-control tests: {sorted(uncovered)}"


def test_only_the_public_allow_list_uses_allow_any():
    for route, callback in iter_routes(get_resolver().url_patterns):
        view_class = getattr(callback, "cls", None) or getattr(callback, "view_class", None)
        names = [getattr(p, "__name__", "") for p in view_class.permission_classes]
        allows_anyone = any(n == "AllowAny" for n in names)
        assert allows_anyone == (route in PUBLIC_ROUTES), route


def test_permission_classes_encode_the_documented_roles():
    assert IsAdmin.allowed_roles == frozenset({Role.ADMIN})
    assert IsAnyRole.allowed_roles == frozenset(ALL)
