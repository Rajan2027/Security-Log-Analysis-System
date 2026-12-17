"""Base settings shared by all environments.

Security posture (see docs/06_SECURITY/SECURITY_REQUIREMENTS.md):
- secrets come from the environment, never from code;
- deny-by-default API permissions;
- Argon2id password hashing, minimum password length 12;
- no Django admin site and no staticfiles app (API-only backend).
"""

import os
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env_list(name: str, default: str = "") -> list[str]:
    """Read a comma-separated environment variable into a list."""
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "core",
    "accounts",
    "audit",
    "logs",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.middleware.SecurityHeadersMiddleware",
]

AUTH_USER_MODEL = "accounts.User"

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# No templates: this backend serves JSON only.
TEMPLATES: list[dict] = []

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("SLA_DB_NAME", "sla"),
        "USER": os.environ.get("SLA_DB_USER", "sla"),
        "PASSWORD": os.environ.get("SLA_DB_PASSWORD", ""),
        "HOST": os.environ.get("SLA_DB_HOST", "localhost"),
        "PORT": os.environ.get("SLA_DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        # A runaway query is cancelled by PostgreSQL instead of tying up the server (SR-API-02).
        # 0 disables the limit (used for migrations).
        "OPTIONS": {
            "options": "-c statement_timeout="
            + os.environ.get("SLA_DB_STATEMENT_TIMEOUT_MS", "30000")
        },
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Strong adaptive hashing only (greenfield: no legacy hashers needed).
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True

# Number of trusted reverse proxies in front of the app (0 = none). Used for client IPs.
SLA_PROXY_COUNT = int(os.environ.get("SLA_PROXY_COUNT", "0"))
# Proposed sign-in lockout policy; to be tuned (SR-AUTH-02).
SLA_LOGIN_MAX_FAILURES = int(os.environ.get("SLA_LOGIN_MAX_FAILURES", "5"))
# Failures that lock the ACCOUNT regardless of address (slow or distributed guessing). Much
# higher than the per-address limit above so that it is not a cheap way to lock someone out.
SLA_LOGIN_MAX_FAILURES_ACCOUNT = int(os.environ.get("SLA_LOGIN_MAX_FAILURES_ACCOUNT", "30"))
SLA_LOGIN_LOCKOUT_MINUTES = int(os.environ.get("SLA_LOGIN_LOCKOUT_MINUTES", "15"))
# Absolute session lifetime in addition to the idle timeout below (SR-AUTH-03).
SLA_SESSION_ABSOLUTE_SECONDS = int(os.environ.get("SLA_SESSION_ABSOLUTE_SECONDS", str(12 * 3600)))
# Uploads (M3). The size limit is enforced at nginx (12 MB wall), on Content-Length, and on the
# saved size.
SLA_MAX_UPLOAD_BYTES = int(os.environ.get("SLA_MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
SLA_UPLOAD_DIR = os.environ.get("SLA_UPLOAD_DIR", str(BASE_DIR / "uploads"))
SLA_JOB_MAX_ATTEMPTS = int(os.environ.get("SLA_JOB_MAX_ATTEMPTS", "3"))
SLA_JOB_STALE_SECONDS = int(os.environ.get("SLA_JOB_STALE_SECONDS", "900"))
# Least-privilege database role used by the running web process (core/dbgrants.py).
SLA_DB_RUNTIME_USER = os.environ.get("SLA_DB_RUNTIME_USER", "sla_runtime")

# Request throttles keep their counters in the cache. The default in-memory cache is private to
# each gunicorn worker (limits are multiplied by the worker count) and is lost on restart, so use
# a cache that all workers of the app container share.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": os.environ.get("SLA_CACHE_DIR", str(Path(tempfile.gettempdir()) / "sla-cache")),
    }
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.ApiSessionAuthentication"],
    "EXCEPTION_HANDLER": "core.exceptions.api_exception_handler",
    "NUM_PROXIES": SLA_PROXY_COUNT,
    # Deny by default: every view must opt in to wider access explicitly.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    # Proposed defaults; to be tuned and measured (NFR-PERF / SR-API-02).
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": "600/min",
        "login": "10/min",
        "upload": "30/hour",
    },
}

# Sessions: idle timeout of 30 minutes, refreshed on activity (SR-AUTH-03).
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 30 * 60
SESSION_SAVE_EVERY_REQUEST = True
CSRF_COOKIE_SAMESITE = "Lax"

# Hard ceilings for request bodies at the framework level (an application-level
# upload limit is added in milestone M3).
DATA_UPLOAD_MAX_MEMORY_SIZE = 1 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 1 * 1024 * 1024

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("SLA_LOG_LEVEL", "INFO")},
}
