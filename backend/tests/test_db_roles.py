"""Least-privilege database role (SR-DB-01, SR-AUD-02). Needs a real PostgreSQL."""

import psycopg
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from psycopg import sql

from core.dbgrants import apply_grants

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        connection.vendor != "postgresql", reason="needs a real PostgreSQL database"
    ),
]

ROLE = "sla_runtime_test"
PASSWORD = "runtime-role-test-password-1"


def conninfo(user=None, password=None):
    s = connection.settings_dict
    return dict(
        host=s["HOST"], port=s["PORT"], dbname=s["NAME"],
        user=user or s["USER"], password=password or s["PASSWORD"],
    )  # fmt: skip


@pytest.fixture
def runtime_role():
    """Grant on a separate autocommit connection so the role is visible to a second login."""
    owner = psycopg.connect(**conninfo(), autocommit=True)
    try:
        with owner.cursor() as cur:
            apply_grants(
                cur, database=connection.settings_dict["NAME"], role=ROLE, password=PASSWORD
            )
        yield
    finally:
        # The role owns nothing, so revoke its privileges and drop it. (DROP OWNED BY is not
        # available to a plain CREATEROLE user on PostgreSQL 16+.)
        db = sql.Identifier(connection.settings_dict["NAME"])
        role = sql.Identifier(ROLE)
        with owner.cursor() as cur:
            for template in (
                "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {r}",
                "REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {r}",
                "REVOKE ALL ON SCHEMA public FROM {r}",
                "REVOKE ALL ON DATABASE {d} FROM {r}",
                "DROP ROLE IF EXISTS {r}",
            ):
                cur.execute(sql.SQL(template).format(r=role, d=db))
        owner.close()


def test_runtime_role_can_work_with_data_but_not_change_the_schema_or_audit_history(runtime_role):
    with psycopg.connect(**conninfo(ROLE, PASSWORD)) as conn:  # transaction is rolled back on exit
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM accounts_user")  # can read
        cur.execute("SELECT count(*) FROM audit_records")
        cur.execute(  # can append audit records
            "INSERT INTO audit_records "
            "(at, actor_username, action, object_type, object_id, user_agent, details) "
            "VALUES (now(), '', 'test.insert', '', '', '', '{}')"
        )
        conn.rollback()  # keep the (append-only) table clean for other tests

    denied = [
        "UPDATE audit_records SET action = 'x'",
        "DELETE FROM audit_records",
        "TRUNCATE audit_records",
        "INSERT INTO django_migrations (app, name, applied) VALUES ('x', 'y', now())",
        "DELETE FROM django_migrations",
        "CREATE TABLE should_not_exist (id int)",
        "DROP TABLE accounts_user",
        "ALTER TABLE accounts_user ADD COLUMN x int",
    ]
    for statement in denied:
        with psycopg.connect(**conninfo(ROLE, PASSWORD)) as conn:
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.cursor().execute(statement)


def test_runtime_role_is_not_privileged(runtime_role):
    with psycopg.connect(**conninfo()) as conn:
        row = conn.execute(
            "SELECT rolsuper, rolcreatedb, rolcreaterole, rolinherit "
            "FROM pg_roles WHERE rolname = %s",
            [ROLE],
        ).fetchone()
    assert row == (False, False, False, False)


def test_grants_are_idempotent_and_rotate_the_password(runtime_role):
    owner = psycopg.connect(**conninfo(), autocommit=True)
    with owner.cursor() as cur:
        apply_grants(
            cur,
            database=connection.settings_dict["NAME"],
            role=ROLE,
            password="another-long-password-2",
        )
    owner.close()
    with psycopg.connect(**conninfo(ROLE, "another-long-password-2")) as conn:
        conn.cursor().execute("SELECT 1")


@pytest.mark.parametrize("role,password", [("Bad;Role", PASSWORD), ("ok_role", "short")])
def test_grants_reject_unsafe_input(role, password):
    with connection.cursor() as cur, pytest.raises(ValueError):
        apply_grants(cur, database="x", role=role, password=password)


def test_command_requires_a_strong_runtime_password(monkeypatch):
    monkeypatch.delenv("SLA_DB_RUNTIME_PASSWORD", raising=False)
    with pytest.raises(CommandError, match="at least 16"):
        call_command("apply_db_grants")


def test_grants_refuse_a_privileged_existing_role():
    owner = psycopg.connect(**conninfo(), autocommit=True)
    try:
        with owner.cursor() as cur:
            cur.execute(f"CREATE ROLE {ROLE} LOGIN CREATEDB PASSWORD '{PASSWORD}'")
            with pytest.raises(ValueError, match="elevated privileges"):
                apply_grants(
                    cur, database=connection.settings_dict["NAME"], role=ROLE, password=PASSWORD
                )
    finally:
        with owner.cursor() as cur:
            cur.execute(f"DROP ROLE IF EXISTS {ROLE}")
        owner.close()
