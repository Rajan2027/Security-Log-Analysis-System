"""Container health check: succeeds only when the API answers its liveness endpoint.

Runs inside the app container. It sends the first permitted Host name (and the proxy header
that production settings trust) so Django's host validation and HTTPS redirect do not reject it.
"""

import os
import sys
import urllib.request

host = os.environ.get("SLA_ALLOWED_HOSTS", "localhost").split(",")[0].strip() or "localhost"
request = urllib.request.Request(
    "http://127.0.0.1:8000/api/v1/health/live/",
    headers={"Host": host, "X-Forwarded-Proto": "https"},
)
try:
    with urllib.request.urlopen(request, timeout=3) as response:  # noqa: S310  (fixed local URL)
        sys.exit(0 if response.status == 200 else 1)
except Exception:  # any failure means "not healthy yet"
    sys.exit(1)
