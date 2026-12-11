import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from core.dbgrants import apply_grants


class Command(BaseCommand):
    help = (
        "Create/refresh the least-privilege PostgreSQL runtime role. Run with the OWNER "
        "database credentials after every `migrate` (idempotent)."
    )

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            self.stdout.write("Not PostgreSQL: nothing to do.")
            return
        password = os.environ.get("SLA_DB_RUNTIME_PASSWORD", "")
        try:
            with connection.cursor() as cursor:
                apply_grants(
                    cursor,
                    database=connection.settings_dict["NAME"],
                    role=settings.SLA_DB_RUNTIME_USER,
                    password=password,
                )
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f"Runtime role '{settings.SLA_DB_RUNTIME_USER}' is configured.")
