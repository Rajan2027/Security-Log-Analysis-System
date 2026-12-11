"""The only supported way to write audit records."""

import re

from core.net import client_ip

from .models import AuditRecord

CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")  # NUL would also crash PostgreSQL text inserts
FORBIDDEN_DETAIL_KEYS = ("password", "token", "secret", "session", "cookie", "authorization")


def clean(value: str, limit: int) -> str:
    return CONTROL_CHARS.sub("", str(value))[:limit]


def _safe_details(details: dict | None) -> dict:
    safe = {}
    for key, value in (details or {}).items():
        if any(word in key.lower() for word in FORBIDDEN_DETAIL_KEYS):
            continue  # defensive: secrets must never reach the audit trail
        safe[clean(key, 64)] = clean(value, 500) if isinstance(value, str) else value
    return safe


def record(action, *, request=None, actor=None, object_type="", object_id="", details=None):
    """Write one audit record. Failures propagate (fail closed): an action that cannot be
    audited must not silently succeed."""
    if actor is None and request is not None:
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            actor = user
    return AuditRecord.objects.create(
        actor_id=getattr(actor, "pk", None),
        actor_username=clean(getattr(actor, "username", ""), 150),
        action=action,
        object_type=clean(object_type, 64),
        object_id=clean(object_id, 64),
        ip=client_ip(request) if request is not None else None,
        user_agent=clean(request.META.get("HTTP_USER_AGENT", ""), 256)
        if request is not None
        else "",
        details=_safe_details(details),
    )
