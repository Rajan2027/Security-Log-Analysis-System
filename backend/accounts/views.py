import time

from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from audit import actions
from audit.services import record
from core.exceptions import error_body
from core.net import client_ip

from . import lockout
from .models import User
from .permissions import IsAnyRole
from .serializers import LoginSerializer, UserSerializer


class CsrfView(APIView):
    """Sets the CSRF cookie so the single-page app can send it back in a header."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"status": "ok"})


@method_decorator(csrf_protect, name="dispatch")  # also protects against login CSRF
class LoginView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username = serializer.validated_data["username"]
        password = serializer.validated_data["password"]
        http_request = request._request
        counters = lockout.keys_for(username, client_ip(http_request))

        remaining = max(lockout.seconds_remaining(key) for key, _ in counters)
        if remaining:
            record(actions.LOGIN_BLOCKED, request=http_request)
            return self._locked(remaining)

        user = authenticate(http_request, username=username, password=password)
        if user is None:
            # The same code path and response for unknown users and wrong passwords.
            known = User.objects.filter(username__iexact=username.strip()).first()
            locked_now = any([lockout.register_failure(key, limit) for key, limit in counters])
            # Only an existing account's id is recorded. A submitted name is never stored: it
            # might be a password typed into the wrong box (SR-PRV-02).
            record(actions.LOGIN_FAILED, request=http_request, actor=known,
                   details={"reason": "invalid_credentials"})  # fmt: skip
            if locked_now:
                record(actions.ACCOUNT_LOCKED, request=http_request, actor=known)
                return self._locked(max(lockout.seconds_remaining(key) for key, _ in counters))
            return Response(
                error_body("invalid_credentials", "The username or password is incorrect."),
                status=status.HTTP_401_UNAUTHORIZED,
            )

        lockout.register_success([key for key, _ in counters])
        login(http_request, user)  # rotates the session key and the CSRF token
        http_request.session["login_at"] = int(time.time())
        record(actions.LOGIN_SUCCEEDED, request=http_request, actor=user)
        return Response({"user": UserSerializer(user).data})

    @staticmethod
    def _locked(seconds):
        return Response(
            error_body("locked", "Too many failed sign-in attempts. Please try again later."),
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(seconds)},
        )


class LogoutView(APIView):
    permission_classes = [IsAnyRole]

    def post(self, request):
        record(actions.LOGOUT, request=request._request, actor=request.user)
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAnyRole]

    def get(self, request):
        return Response({"user": UserSerializer(request.user).data})
