import getpass
import os

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Role, User
from audit import actions
from audit.services import record


class Command(BaseCommand):
    help = "Create the first Admin account. Refuses to run if an Admin already exists."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)

    def handle(self, *args, **options):
        password = os.environ.get("SLA_ADMIN_PASSWORD") or self._prompt()
        with transaction.atomic():
            if User.objects.filter(role=Role.ADMIN).exists():
                raise CommandError("An Admin already exists; use the user-management features.")
            candidate = User(username=options["username"], email=options["email"])
            try:
                validate_password(password, user=candidate)
            except ValidationError as exc:
                raise CommandError("Password rejected: " + " ".join(exc.messages)) from exc
            user = User.objects.create_user(
                options["username"], options["email"], password, role=Role.ADMIN
            )
            record(actions.USER_CREATED, object_type="user", object_id=str(user.pk),
                   details={"role": "admin", "via": "create_first_admin"})  # fmt: skip
        self.stdout.write(self.style.SUCCESS(f"Admin '{user.username}' created."))

    @staticmethod
    def _prompt():
        first = getpass.getpass("Password: ")
        if first != getpass.getpass("Password (again): "):
            raise CommandError("Passwords do not match.")
        return first
