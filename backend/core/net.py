"""Client IP resolution that never trusts a spoofable header blindly."""

import ipaddress

from django.conf import settings


def client_ip(request) -> str | None:
    """Return the client address.

    With SLA_PROXY_COUNT = 0 only REMOTE_ADDR is used. With N trusted proxies in front
    (for example the nginx container), the address that the outermost trusted proxy
    recorded is taken from the right-hand side of X-Forwarded-For, so values a client
    prepends cannot override it.
    """
    remote = request.META.get("REMOTE_ADDR")
    proxies = settings.SLA_PROXY_COUNT
    if proxies <= 0:
        return remote
    parts = [
        p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()
    ]
    candidate = parts[-proxies] if len(parts) >= proxies else remote
    try:
        return str(ipaddress.ip_address(candidate))
    except (ValueError, TypeError):
        return remote
