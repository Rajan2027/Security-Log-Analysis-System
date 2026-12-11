import time

from django.conf import settings
from rest_framework.authentication import SessionAuthentication


class ApiSessionAuthentication(SessionAuthentication):
    """Session auth that (1) answers 401 rather than 403 for anonymous callers and
    (2) enforces an absolute session lifetime on top of the idle timeout (SR-AUTH-03)."""

    def authenticate(self, request):
        result = super().authenticate(request)  # also enforces CSRF for signed-in users
        if result is None:
            return None
        login_at = request._request.session.get("login_at")
        if (
            not isinstance(login_at, int)
            or time.time() - login_at > settings.SLA_SESSION_ABSOLUTE_SECONDS
        ):
            request._request.session.flush()
            return None
        return result

    def authenticate_header(self, request):
        return 'Session realm="api"'
