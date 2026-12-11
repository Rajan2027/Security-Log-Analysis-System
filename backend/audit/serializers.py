from rest_framework import serializers

from .models import AuditRecord


class AuditRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditRecord
        fields = [
            "id", "at", "actor_id", "actor_username", "action",
            "object_type", "object_id", "ip", "user_agent", "details",
        ]  # fmt: skip
        read_only_fields = fields


class AuditFilterSerializer(serializers.Serializer):
    action = serializers.CharField(required=False, max_length=64)
    actor = serializers.CharField(required=False, max_length=150)
    from_ = serializers.DateTimeField(required=False)
    to = serializers.DateTimeField(required=False)
