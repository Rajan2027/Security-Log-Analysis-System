"""PostgreSQL only: make audit_records physically append-only, even for the table owner.

(Superusers can still drop triggers; that is outside this application's threat model.)
Note: TRUNCATE is blocked too, so tests must not use transactional flush on this table.
"""
from django.db import migrations

CREATE = """
CREATE FUNCTION audit_records_block_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_records is append-only';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_records_no_update_delete
BEFORE UPDATE OR DELETE ON audit_records
FOR EACH ROW EXECUTE FUNCTION audit_records_block_mutation();

CREATE TRIGGER audit_records_no_truncate
BEFORE TRUNCATE ON audit_records
FOR EACH STATEMENT EXECUTE FUNCTION audit_records_block_mutation();
"""
DROP = """
DROP TRIGGER IF EXISTS audit_records_no_truncate ON audit_records;
DROP TRIGGER IF EXISTS audit_records_no_update_delete ON audit_records;
DROP FUNCTION IF EXISTS audit_records_block_mutation();
"""


def forwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(CREATE)


def backwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DROP)


class Migration(migrations.Migration):
    dependencies = [("audit", "0001_initial")]
    operations = [migrations.RunPython(forwards, backwards)]
