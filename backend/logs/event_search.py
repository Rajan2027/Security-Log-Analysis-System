"""Event search: validated filters, safe sorting and the query itself (FR-SRCH, SR-API-01).

Every value is validated, then applied through the ORM (parameterised SQL). Sorting is limited
to an allow-list and always ends with the primary key so paging never skips or repeats a row.
Unknown query parameters are REJECTED: a typo such as ``severty=high`` must never silently
return an unfiltered list.
"""

import ipaddress

from django.db import connection
from django.db.models import Case, IntegerField, Value, When
from rest_framework import serializers

from core.exceptions import ApiProblem

from .models import Event, Severity
from .parsing.authlog import EVENT_TYPES

PAGING_PARAMS = {"page", "page_size"}
SORT_FIELDS = ("event_time", "source_ip", "username", "hostname", "event_type", "severity")
ORDERING_CHOICES = [*SORT_FIELDS, *(f"-{name}" for name in SORT_FIELDS)]
SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


class EventFilterSerializer(serializers.Serializer):
    from_ = serializers.DateTimeField(required=False)  # query parameter "from" (inclusive)
    to = serializers.DateTimeField(required=False)  # inclusive
    severity = serializers.ListField(
        child=serializers.ChoiceField(choices=Severity.choices), required=False
    )
    source_ip = serializers.CharField(required=False, max_length=64)
    username = serializers.CharField(required=False, max_length=256, trim_whitespace=False)
    hostname = serializers.CharField(required=False, max_length=255)
    event_type = serializers.ListField(
        child=serializers.ChoiceField(choices=sorted(EVENT_TYPES)), required=False
    )
    source = serializers.IntegerField(required=False, min_value=1)
    upload = serializers.IntegerField(required=False, min_value=1)
    q = serializers.CharField(
        required=False,
        min_length=3,
        max_length=200,
        trim_whitespace=False,
        error_messages={"min_length": "Enter at least 3 characters to search the message text."},
    )
    ordering = serializers.ChoiceField(
        choices=ORDERING_CHOICES, required=False, default="-event_time"
    )

    def validate_source_ip(self, value):
        value = value.strip()
        try:
            if "/" in value:
                return ("cidr", ipaddress.ip_network(value, strict=False))
            return ("exact", ipaddress.ip_address(value))
        except ValueError:
            raise serializers.ValidationError(
                "Enter an IP address (203.0.113.5, 2001:db8::5) or a network (203.0.113.0/24)."
            ) from None

    def validate(self, attrs):
        if "from_" in attrs and "to" in attrs and attrs["from_"] > attrs["to"]:
            raise serializers.ValidationError({"to": "The end of the range is before its start."})
        return attrs


def parse_filters(query_params) -> dict:
    """Validate the query string. Unknown parameters are an error, not ignored."""
    allowed = {"from", "to", "severity", "source_ip", "username", "hostname", "event_type",
               "source", "upload", "q", "ordering", *PAGING_PARAMS}  # fmt: skip
    unknown = sorted(set(query_params) - allowed)
    if unknown:
        raise ApiProblem(
            400, "unknown_parameter", f"Unknown search parameter(s): {', '.join(unknown)}."
        )
    data = {}
    for key in query_params:
        if key in PAGING_PARAMS:
            continue
        name = "from_" if key == "from" else key
        data[name] = (
            query_params.getlist(key) if key in {"severity", "event_type"} else query_params[key]
        )
    serializer = EventFilterSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def search_events(filters: dict):
    queryset = Event.objects.select_related("source").defer("raw_line", "attributes")
    if "from_" in filters:
        queryset = queryset.filter(event_time__gte=filters["from_"])
    if "to" in filters:
        queryset = queryset.filter(event_time__lte=filters["to"])
    if "severity" in filters:
        queryset = queryset.filter(severity__in=filters["severity"])
    if "source_ip" in filters:
        kind, value = filters["source_ip"]
        if kind == "exact":
            queryset = queryset.filter(source_ip=str(value))
        elif connection.vendor == "postgresql":
            queryset = queryset.filter(source_ip__net_within=str(value))
        else:
            raise ApiProblem(
                400, "cidr_not_supported", "Searching by network (CIDR) needs PostgreSQL."
            )
    if "username" in filters:
        queryset = queryset.filter(username=filters["username"])
    if "hostname" in filters:
        queryset = queryset.filter(hostname=filters["hostname"])
    if "event_type" in filters:
        queryset = queryset.filter(event_type__in=filters["event_type"])
    if "source" in filters:
        queryset = queryset.filter(source_id=filters["source"])
    if "upload" in filters:
        queryset = queryset.filter(upload_id=filters["upload"])
    if "q" in filters:
        queryset = queryset.filter(message__icontains=filters["q"])  # wildcards are escaped
    return order(queryset, filters.get("ordering", "-event_time"))


def order(queryset, ordering: str):
    descending = ordering.startswith("-")
    field = ordering.lstrip("-")
    if field == "severity":  # rank, not alphabetical (info < low < medium < high < critical)
        queryset = queryset.annotate(
            severity_rank=Case(
                *(When(severity=name, then=Value(rank)) for name, rank in SEVERITY_RANK.items()),
                output_field=IntegerField(),
            )
        )
        field = "severity_rank"
    prefix = "-" if descending else ""
    return queryset.order_by(f"{prefix}{field}", f"{prefix}id")
