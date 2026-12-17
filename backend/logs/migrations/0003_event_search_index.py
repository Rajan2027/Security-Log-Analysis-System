"""Keyword search: a trigram index so substring searches ("Failed password", "203.0.113")
do not scan the whole events table (FR-SRCH-02). PostgreSQL only; other databases skip it.

The index is on UPPER(message) because Django's case-insensitive ``icontains`` filter compiles to
``UPPER(message) LIKE UPPER('%text%')``. pg_trgm is a "trusted" extension in PostgreSQL 13+, so the
database owner can create it. Creating the index locks the table against writes while it builds.
"""

from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations

INDEX_SQL = "CREATE INDEX ev_msg_trgm_idx ON logs_event USING gin (UPPER(message) gin_trgm_ops)"


def create_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(INDEX_SQL)


def drop_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("DROP INDEX IF EXISTS ev_msg_trgm_idx")


class Migration(migrations.Migration):
    dependencies = [("logs", "0002_ingestjob")]
    operations = [TrigramExtension(), migrations.RunPython(create_index, drop_index)]
