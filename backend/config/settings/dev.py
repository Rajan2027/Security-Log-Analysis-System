"""Development settings. NEVER use in production."""

from .base import *  # noqa: F403

DEBUG = True
# Development-only key. Production refuses to start without a real secret.
SECRET_KEY = os.environ.get("SLA_SECRET_KEY", "dev-only-insecure-key-do-not-use-in-production")  # noqa: F405,S105
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
