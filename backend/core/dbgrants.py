"""Least-privilege database role for the running application (SR-DB-01, SR-AUD-02).

The OWNER connection runs migrations; the RUNTIME role used by the web process can
read and write data but cannot change the schema, rewrite migration history, or
modify/delete audit records.
"""

import re

from psycopg import sql

IDENT = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
APPEND_ONLY_TABLES = ("audit_records",)
READ_ONLY_TABLES = ("django_migrations",)


def apply_grants(cursor, *, database: str, role: str, password: str) -> None:
    """Idempotently create/refresh the runtime role and its grants."""
    if not IDENT.match(role) or not IDENT.match(database.lower()):
        raise ValueError("Invalid role or database identifier.")
    if len(password) < 16:
        raise ValueError("The runtime role password must be at least 16 characters.")
    cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [role])
    if cursor.fetchone() is None:
        cursor.execute(
            sql.SQL(
                "CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT"
            ).format(sql.Identifier(role), sql.Literal(password))
        )
    else:
        # Only the password is rotated: a non-superuser owner may not restate NOSUPERUSER.
        cursor.execute(
            sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(role), sql.Literal(password)
            )
        )
    # Fail closed: never grant application access to a privileged role.
    cursor.execute(
        "SELECT rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname = %s", [role]
    )
    if any(cursor.fetchone()):
        raise ValueError(f"Role '{role}' has elevated privileges; refusing to use it at runtime.")
    r = sql.Identifier(role)
    statements = [
        sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), r),
        sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(r),
        sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}").format(
            r
        ),
        sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}").format(r),
    ]
    for table in APPEND_ONLY_TABLES:
        statements.append(
            sql.SQL("REVOKE UPDATE, DELETE, TRUNCATE ON TABLE {} FROM {}").format(
                sql.Identifier(table), r
            )
        )
    for table in READ_ONLY_TABLES:
        statements.append(
            sql.SQL("REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE {} FROM {}").format(
                sql.Identifier(table), r
            )
        )
    for statement in statements:
        cursor.execute(statement)
