"""Sign-in failure counting and temporary lockout (SR-AUTH-02)."""

import hashlib
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import LoginThrottle


def key_for(username: str) -> str:
    normalised = username.strip().lower()[:150]
    return hashlib.sha256(("user:" + normalised).encode()).hexdigest()


def seconds_remaining(key: str) -> int:
    row = LoginThrottle.objects.filter(key=key).first()
    if row and row.locked_until and row.locked_until > timezone.now():
        return int((row.locked_until - timezone.now()).total_seconds()) + 1
    return 0


def register_failure(key: str) -> bool:
    """Count a failed attempt. Returns True if this attempt locked the account."""
    now = timezone.now()
    window = timedelta(minutes=settings.SLA_LOGIN_LOCKOUT_MINUTES)
    with transaction.atomic():
        row, _ = LoginThrottle.objects.select_for_update().get_or_create(key=key)
        if row.locked_until and row.locked_until <= now:
            row.failures, row.locked_until = 0, None  # lock expired: start over
        elif now - row.updated_at > window:
            row.failures = 0  # stale failures no longer count
        row.failures += 1
        row.updated_at = now
        locked = row.failures >= settings.SLA_LOGIN_MAX_FAILURES
        if locked:
            row.locked_until = now + window
        row.save()
    return locked


def register_success(key: str) -> None:
    LoginThrottle.objects.filter(key=key).delete()
