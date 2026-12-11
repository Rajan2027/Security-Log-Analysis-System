from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


class Role(models.TextChoices):
    ADMIN = "admin", "Admin"
    ANALYST = "analyst", "Analyst"
    VIEWER = "viewer", "Viewer"


class UserManager(BaseUserManager):
    def get_by_natural_key(self, username):
        # Case-insensitive sign-in; uniqueness is enforced case-insensitively by a constraint.
        return self.get(username__iexact=username)

    def create_user(self, username, email, password, role=Role.VIEWER):
        if not username or not email or not password:
            raise ValueError("username, email and password are required")
        user = self.model(username=username.strip(), email=self.normalize_email(email), role=role)
        user.set_password(password)
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    """Application user. Authorisation is by `role` only (no Django permission tables in use).
    Users are deactivated, never deleted, so audit records keep a stable actor id."""

    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField()
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.VIEWER)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    objects = UserManager()
    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("username"), name="accounts_user_username_ci_uniq"),
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_uniq"),
            models.CheckConstraint(
                condition=Q(role__in=["admin", "analyst", "viewer"]),
                name="accounts_user_role_valid",
            ),
        ]

    def __str__(self):
        return self.username


class LoginThrottle(models.Model):
    """Failed-sign-in counter keyed by a HASH of the submitted username.

    Keyed by hash so that (a) unknown and known usernames behave identically (no account
    enumeration) and (b) a password mistakenly typed into the username box is never stored.
    """

    key = models.CharField(max_length=64, unique=True)
    failures = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(default=timezone.now)
