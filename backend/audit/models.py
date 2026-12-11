from django.db import models
from django.utils import timezone


class AuditImmutableError(Exception):
    """Raised on any attempt to change or delete an audit record."""


class AuditQuerySet(models.QuerySet):
    def update(self, *args, **kwargs):
        raise AuditImmutableError("Audit records are append-only.")

    def delete(self):
        raise AuditImmutableError("Audit records are append-only.")

    def bulk_update(self, *args, **kwargs):
        raise AuditImmutableError("Audit records are append-only.")


class AuditRecord(models.Model):
    """Append-only record of a security-relevant action.

    actor_id is deliberately NOT a foreign key: users are never hard-deleted, and an FK
    with ON DELETE SET NULL would require updating audit rows. actor_username is a snapshot.
    Never store secrets in `details` (SR-PRV-02).
    """

    at = models.DateTimeField(default=timezone.now)
    actor_id = models.BigIntegerField(null=True, blank=True)
    actor_username = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=64)
    object_type = models.CharField(max_length=64, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=256, blank=True)
    details = models.JSONField(default=dict, blank=True)

    objects = AuditQuerySet.as_manager()

    class Meta:
        db_table = "audit_records"
        ordering = ["-at", "-id"]
        indexes = [
            models.Index(fields=["at"], name="audit_at_idx"),
            models.Index(fields=["actor_id", "at"], name="audit_actor_at_idx"),
            models.Index(fields=["action", "at"], name="audit_action_at_idx"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise AuditImmutableError("Audit records are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AuditImmutableError("Audit records are append-only.")
