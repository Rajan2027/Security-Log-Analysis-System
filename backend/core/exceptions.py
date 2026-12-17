"""One consistent error format for the whole API (docs/05_ARCHITECTURE/API_SPECIFICATION.md)."""

from django.db import OperationalError
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler

CODES = {
    exceptions.ValidationError: "validation_error",
    exceptions.NotAuthenticated: "not_authenticated",
    exceptions.AuthenticationFailed: "not_authenticated",
    exceptions.PermissionDenied: "permission_denied",
    exceptions.NotFound: "not_found",
    exceptions.Throttled: "rate_limited",
    exceptions.MethodNotAllowed: "method_not_allowed",
    exceptions.ParseError: "bad_request",
    exceptions.UnsupportedMediaType: "unsupported_media_type",
}


def error_body(
    code: str, message: str, fields: dict | None = None, details: dict | None = None
) -> dict:
    body = {"error": {"code": code, "message": message}}
    if fields:
        body["error"]["fields"] = fields
    if details:
        body["error"]["details"] = details
    return body


class ApiProblem(exceptions.APIException):
    """An expected, client-facing failure with its own HTTP status and machine-readable code."""

    def __init__(self, status: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status_code = status
        self.problem_code = code
        self.problem_message = message
        self.problem_details = details


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        if isinstance(exc, OperationalError) and "statement timeout" in str(exc):
            return Response(
                error_body(
                    "query_timeout",
                    "The search took too long and was cancelled. Narrow the time range or filters.",
                ),
                status=503,
            )
        return None  # unhandled errors become a generic 500 with no internals
    if isinstance(exc, ApiProblem):
        response.data = error_body(
            exc.problem_code, exc.problem_message, details=exc.problem_details
        )
        return response
    code = next((c for cls, c in CODES.items() if isinstance(exc, cls)), "error")
    if isinstance(exc, exceptions.ValidationError):
        response.data = error_body(code, "The request was not valid.", fields=response.data)
    else:
        detail = getattr(exc, "detail", "Error")
        response.data = error_body(code, str(detail))
    return response
