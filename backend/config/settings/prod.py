"""Production settings: secure by default; refuses to start if misconfigured."""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import env_list

DEBUG = False

SECRET_KEY = os.environ.get("SLA_SECRET_KEY", "")  # noqa: F405
if (
    len(SECRET_KEY) < 50
    or SECRET_KEY.startswith("django-insecure")
    or SECRET_KEY.startswith("dev-only")
):
    raise ImproperlyConfigured(
        "SLA_SECRET_KEY must be set to a unique random value of at least 50 characters."
    )

ALLOWED_HOSTS = env_list("SLA_ALLOWED_HOSTS")
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("SLA_ALLOWED_HOSTS must list the permitted host names.")

CSRF_TRUSTED_ORIGINS = env_list("SLA_CSRF_TRUSTED_ORIGINS")

# HTTPS is required outside local development (SR-CFG-04). The reverse proxy
# terminates TLS and must set X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = os.environ.get("SLA_SSL_REDIRECT", "true").lower() == "true"  # noqa: F405
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
