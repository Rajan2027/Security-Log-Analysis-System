"""Sign-in failure counting and temporary lockout (SR-AUTH-02)."""

import hashlib
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import LoginThrottle


def key_for(username: str, ip: str | None = None) -> str:
    """Hash of the username, or of the (username, client address) pair when ``ip`` is given."""
    normalised = username.strip().lower()[:150]
    material = "user:" + normalised + ("" if ip is None else "|ip:" + ip)
    return hashlib.sha256(material.encode()).hexdigest()


def keys_for(username: str, ip: str | None) -> list[tuple[str, int]]:
    """The counters that apply to one attempt, each with the failure count that locks it.

    - (username, address): a few failures lock only THAT address out of that account, so a
      stranger guessing at ``admin`` cannot lock the real administrator out (SR-AUTH-02).
    - username alone, with a much higher limit: still stops a slow or distributed guess against
      one account, at a volume that is expensive for an attacker to use as a denial of service.
    """
    return [
        (key_for(username, ip or "unknown"), settings.SLA_LOGIN_MAX_FAILURES),
        (key_for(username), settings.SLA_LOGIN_MAX_FAILURES_ACCOUNT),
    ]


def seconds_remaining(key: str) -> int:
    row = LoginThrottle.objects.filter(key=key).first()
    if row and row.locked_until and row.locked_until > timezone.now():
        return int((row.locked_until - timezone.now()).total_seconds()) + 1
    return 0


def register_failure(key: str, max_failures: int | None = None) -> bool:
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
        locked = row.failures >= (max_failures or settings.SLA_LOGIN_MAX_FAILURES)
        if locked:
            row.locked_until = now + window
        row.save()
    return locked


def register_success(keys: list[str]) -> None:
    LoginThrottle.objects.filter(key__in=keys).delete()
