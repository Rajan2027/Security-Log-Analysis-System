"""Test settings.

If SLA_DB_HOST is set, tests run against PostgreSQL (the real target).
Otherwise they fall back to SQLite, which is ONLY acceptable while no test
touches PostgreSQL-specific behaviour (inet, ON CONFLICT, full-text search,
DB role permissions). From milestone M2 those need a real PostgreSQL.
"""

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "test-only-key-not-secret"  # noqa: S105
ALLOWED_HOSTS = ["testserver", "localhost"]
# Fast hasher is NOT used: tests must exercise the real Argon2 configuration.

if not os.environ.get("SLA_DB_HOST"):  # noqa: F405
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# Tests make many requests from one address; the throttle itself is tested explicitly
# with a low rate in tests/test_auth.py.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100000/min",
        "user": "100000/min",
        "login": "100000/min",
        "upload": "100000/min",
    },
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}
