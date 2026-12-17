from datetime import UTC, datetime

from rest_framework import serializers

from audit.services import clean

from .models import Event, LogType, ParseFailure, Upload, UploadStatus
from .validation import is_valid_timezone


class UploadCreateSerializer(serializers.Serializer):
    file = serializers.FileField(allow_empty_file=True, use_url=False)
    log_type = serializers.ChoiceField(choices=LogType.choices)
    source_name = serializers.CharField(max_length=100)
    timezone = serializers.CharField(max_length=64)
    assumed_year = serializers.IntegerField(min_value=1990)

    def validate_source_name(self, value):
        value = clean(value, 100).strip()
        if not value:
            raise serializers.ValidationError("Enter a name for this log source.")
        return value

    def validate_timezone(self, value):
        if not is_valid_timezone(value.strip()):
            raise serializers.ValidationError(
                "Choose a valid IANA time zone, for example UTC or Asia/Kolkata."
            )
        return value.strip()

    def validate_assumed_year(self, value):
        if value > datetime.now(UTC).year + 1:
            raise serializers.ValidationError("The year cannot be in the future.")
        return value


class UploadSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)
    uploaded_by = serializers.SerializerMethodField()
    lines_parsed = serializers.SerializerMethodField()
    warnings = serializers.SerializerMethodField()

    class Meta:
        model = Upload
        fields = [
            "id", "original_filename", "source_name", "log_type", "timezone", "assumed_year",
            "status", "size_bytes", "sha256", "lines_read", "lines_blank", "lines_parsed",
            "events_stored", "duplicates_skipped", "lines_failed", "failures_capped",
            "year_rollovers", "alerts_created", "error_message", "uploaded_by", "created_at",
            "started_at", "finished_at", "warnings",
        ]  # fmt: skip
        read_only_fields = fields

    def get_uploaded_by(self, obj):
        return obj.uploaded_by.username if obj.uploaded_by_id else None

    def get_lines_parsed(self, obj):
        return obj.events_stored + obj.duplicates_skipped

    def get_warnings(self, obj):
        if obj.status != UploadStatus.DONE:
            return []
        warnings = []
        parsed = obj.events_stored + obj.duplicates_skipped
        if obj.lines_read == 0:
            warnings.append("The file contained no log lines.")
        elif parsed == 0:
            warnings.append(
                "No line could be parsed. Check the log type, the year and the time zone."
            )
        elif obj.lines_failed * 2 > obj.lines_read:
            warnings.append("More than half of the lines could not be parsed.")
        if obj.failures_capped:
            warnings.append("Only the first 1000 failed lines are listed.")
        if obj.year_rollovers:
            warnings.append(
                f"The year advanced {obj.year_rollovers} time(s) during the file "
                "(December to January)."
            )
        if self.context.get("detail"):
            flagged = Event.objects.filter(
                upload=obj, attributes__has_key="timestamp_dst_issue"
            ).count()
            if flagged:
                warnings.append(
                    f"{flagged} event time(s) fall on a daylight-saving change "
                    "and may be off by an hour."
                )
        return warnings


class FailureSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParseFailure
        fields = ["id", "line_no", "reason", "raw_line"]
        read_only_fields = fields


class EventListSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)
    message = serializers.SerializerMethodField()
    message_truncated = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id", "event_time", "source_ip", "username", "hostname", "event_type", "category",
            "severity", "process", "message", "message_truncated", "source_name", "upload_id",
            "line_no",
        ]  # fmt: skip
        read_only_fields = fields

    LIST_MESSAGE_LIMIT = 300

    def get_message(self, obj):
        return obj.message[: self.LIST_MESSAGE_LIMIT]

    def get_message_truncated(self, obj):
        return len(obj.message) > self.LIST_MESSAGE_LIMIT


class EventDetailSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)
    upload = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id", "event_time", "ingested_at", "source_ip", "dest_ip", "username", "hostname",
            "category", "event_type", "severity", "protocol", "port", "process", "pid", "message",
            "raw_line", "raw_truncated", "attributes", "line_no", "source_id", "source_name",
            "upload",
        ]  # fmt: skip
        read_only_fields = fields

    def get_upload(self, obj):
        return {"id": obj.upload_id, "original_filename": obj.upload.original_filename}
