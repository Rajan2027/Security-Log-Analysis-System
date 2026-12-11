import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import Role, User
from audit import actions
from audit.models import AuditRecord

from .conftest import STRONG_PASSWORD

pytestmark = pytest.mark.django_db


def run(monkeypatch, password=STRONG_PASSWORD, username="rajan", email="rajan@example.org"):
    monkeypatch.setenv("SLA_ADMIN_PASSWORD", password)
    call_command("create_first_admin", username=username, email=email)


def test_creates_an_admin_and_audits_it(monkeypatch, capsys):
    run(monkeypatch)
    user = User.objects.get(username="rajan")
    assert user.role == Role.ADMIN and user.check_password(STRONG_PASSWORD)
    assert user.password.startswith("argon2$")
    assert AuditRecord.objects.filter(action=actions.USER_CREATED, object_id=str(user.pk)).exists()
    assert STRONG_PASSWORD not in capsys.readouterr().out


def test_refuses_when_an_admin_already_exists(monkeypatch, make_user):
    make_user(Role.ADMIN)
    with pytest.raises(CommandError, match="already exists"):
        run(monkeypatch)


def test_non_admin_users_do_not_block_setup(monkeypatch, make_user):
    make_user(Role.ANALYST)
    run(monkeypatch)
    assert User.objects.filter(role=Role.ADMIN).count() == 1


@pytest.mark.parametrize("weak", ["short1", "password1234", "rajan@example.org"])
def test_rejects_weak_passwords(monkeypatch, weak):
    with pytest.raises(CommandError, match="Password rejected"):
        run(monkeypatch, password=weak)
    assert not User.objects.exists()
