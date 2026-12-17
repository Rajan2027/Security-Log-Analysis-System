from django.apps import AppConfig


class LogsConfig(AppConfig):
    name = "logs"

    def ready(self):
        from . import lookups  # noqa: F401  (registers the CIDR lookup)
