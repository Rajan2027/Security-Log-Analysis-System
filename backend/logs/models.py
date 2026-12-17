"""Log storage: sources, uploads, normalised events and parse failures.

See docs/05_ARCHITECTURE/DATABASE_DESIGN.md and PARSING_SPECIFICATION.md.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone as dj_timezone


class Severity(models.TextChoices):
    """Severity of an individual EVENT (not of an alert)."""

    INFO = "info", "Informational"
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class LogType(models.TextChoices):
    AUTH_LOG = "auth_log", "Linux authentication log"


class UploadStatus(models.TextChoices):
    QUEUED = "queued", "Queued"
    RUNNING = "running", "Running"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"


class LogSource(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=500, blank=True)
    default_timezone = models.CharField(max_length=64, default="UTC")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    created_at = models.DateTimeField(default=dj_timezone.now)

    def __str__(self):
        return self.name


class Upload(models.Model):
    source = models.ForeignKey(LogSource, on_delete=models.PROTECT, related_name="uploads")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    original_filename = models.CharField(max_length=255, blank=True)  # display only, never a path
    stored_name = models.CharField(max_length=64, blank=True)  # random, never user-derived
    sha256 = models.CharField(max_length=64)
    size_bytes = models.BigIntegerField(default=0)
    log_type = models.CharField(max_length=32, choices=LogType.choices)
    timezone = models.CharField(max_length=64, default="UTC")
    assumed_year = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=UploadStatus.choices, default=UploadStatus.QUEUED
    )
    # Invariant when done: lines_read == events_stored + duplicates_skipped + lines_failed
    lines_read = models.PositiveIntegerField(default=0)
    lines_blank = models.PositiveIntegerField(default=0)
    events_stored = models.PositiveIntegerField(default=0)
    duplicates_skipped = models.PositiveIntegerField(default=0)
    lines_failed = models.PositiveIntegerField(default=0)
    failures_capped = models.BooleanField(default=False)
    year_rollovers = models.PositiveSmallIntegerField(default=0)
    alerts_created = models.PositiveIntegerField(default=0)
    error_message = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(default=dj_timezone.now)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "sha256"], name="upload_source_sha_uniq")
        ]


class Event(models.Model):
    upload = models.ForeignKey(Upload, on_delete=models.CASCADE, related_name="events")
    source = models.ForeignKey(LogSource, on_delete=models.PROTECT, related_name="events")
    line_no = models.PositiveIntegerField()
    event_time = models.DateTimeField()  # always UTC
    ingested_at = models.DateTimeField(default=dj_timezone.now)
    source_ip = models.GenericIPAddressField(null=True, blank=True)  # PostgreSQL inet
    dest_ip = models.GenericIPAddressField(null=True, blank=True)
    username = models.CharField(max_length=256, blank=True)
    hostname = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=32)
    event_type = models.CharField(max_length=48)
    severity = models.CharField(max_length=16, choices=Severity.choices)
    protocol = models.CharField(max_length=16, blank=True)
    port = models.IntegerField(null=True, blank=True)  # destination/service port (unknown for ssh)
    process = models.CharField(max_length=64, blank=True)
    pid = models.BigIntegerField(null=True, blank=True)
    message = models.TextField()
    raw_line = (
        models.TextField()
    )  # neutralised (control characters escaped), never altered otherwise
    raw_truncated = models.BooleanField(default=False)
    attributes = models.JSONField(default=dict, blank=True)  # small, parser-specific extras
    dedup_hash = models.CharField(max_length=64)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "dedup_hash"], name="event_source_hash_uniq"),
            models.CheckConstraint(
                condition=Q(severity__in=["info", "low", "medium", "high", "critical"]),
                name="event_severity_valid",
            ),
            models.CheckConstraint(
                condition=Q(port__isnull=True) | Q(port__gte=0, port__lte=65535),
                name="event_port_range",
            ),
        ]
        indexes = [
            models.Index(fields=["event_time"], name="ev_time_idx"),
            models.Index(fields=["source_ip", "event_time"], name="ev_srcip_time_idx"),
            models.Index(fields=["username", "event_time"], name="ev_user_time_idx"),
            models.Index(fields=["hostname", "event_time"], name="ev_host_time_idx"),
            models.Index(fields=["severity", "event_time"], name="ev_sev_time_idx"),
            models.Index(fields=["event_type", "event_time"], name="ev_type_time_idx"),
            models.Index(fields=["source", "event_time"], name="ev_source_time_idx"),
            models.Index(fields=["upload"], name="ev_upload_idx"),
        ]


class ParseFailure(models.Model):
    upload = models.ForeignKey(Upload, on_delete=models.CASCADE, related_name="failures")
    line_no = models.PositiveIntegerField()
    reason = models.CharField(max_length=64)
    raw_line = models.TextField()  # neutralised and truncated


class JobState(models.TextChoices):
    QUEUED = "queued", "Queued"
    RUNNING = "running", "Running"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"


class IngestJob(models.Model):
    """Work queue entry (PostgreSQL-backed; claimed with SELECT ... FOR UPDATE SKIP LOCKED)."""

    upload = models.OneToOneField(Upload, on_delete=models.CASCADE, related_name="job")
    state = models.CharField(max_length=16, choices=JobState.choices, default=JobState.QUEUED)
    attempts = models.PositiveSmallIntegerField(default=0)
    locked_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=dj_timezone.now)

    class Meta:
        indexes = [models.Index(fields=["state", "created_at"], name="job_state_created_idx")]
