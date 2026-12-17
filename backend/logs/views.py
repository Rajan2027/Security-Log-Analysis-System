import logging

from django.conf import settings
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsAnalystOrAdmin, IsAnyRole
from audit import actions
from audit.services import record
from core.exceptions import ApiProblem
from core.pagination import EventPagination, StandardPagination

from . import storage
from .event_search import parse_filters, search_events
from .models import Event, IngestJob, LogSource, ParseFailure, Severity, Upload, UploadStatus
from .parsing.authlog import EVENT_TYPES
from .serializers import (
    EventDetailSerializer,
    EventListSerializer,
    FailureSerializer,
    UploadCreateSerializer,
    UploadSerializer,
)
from .validation import SAMPLE_BYTES, check_extension, clean_filename, sniff

logger = logging.getLogger(__name__)
MULTIPART_OVERHEAD = 256 * 1024  # form fields and boundaries around the file


class UploadListCreateView(APIView):
    """GET: list uploads (any role). POST: upload a log file (Analyst or Admin)."""

    parser_classes = [MultiPartParser]

    def get_permissions(self):
        return [(IsAnalystOrAdmin if self.request.method == "POST" else IsAnyRole)()]

    def get_throttles(self):
        if self.request.method == "POST":
            self.throttle_scope = "upload"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def get(self, request):
        queryset = Upload.objects.select_related("source", "uploaded_by").order_by(
            "-created_at", "-id"
        )
        wanted = request.query_params.get("status")
        if wanted:
            if wanted not in UploadStatus.values:
                raise ApiProblem(400, "validation_error", "Unknown status filter.")
            queryset = queryset.filter(status=wanted)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(UploadSerializer(page, many=True).data)

    def post(self, request):
        self._check_declared_size(request)
        serializer = UploadCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        upload_file = data["file"]

        name = clean_filename(upload_file.name)
        check_extension(name)
        if upload_file.size == 0:
            raise ApiProblem(400, "empty_file", "The file is empty.")
        if upload_file.size > settings.SLA_MAX_UPLOAD_BYTES:
            raise self._too_large()
        sample = upload_file.read(SAMPLE_BYTES)
        upload_file.seek(0)
        sniff(sample)

        try:
            stored_name, sha256, size = storage.save_stream(upload_file.chunks())
        except storage.FileTooLarge:
            raise self._too_large() from None

        try:
            with transaction.atomic():
                source, created = LogSource.objects.get_or_create(
                    name=data["source_name"],
                    defaults={"default_timezone": data["timezone"], "created_by": request.user},
                )
                existing = Upload.objects.filter(source=source, sha256=sha256).first()
                if existing:
                    raise ApiProblem(
                        409,
                        "duplicate_upload",
                        "This exact file was already uploaded for this log source.",
                        details={"existing_upload_id": existing.pk},
                    )
                upload = Upload.objects.create(
                    source=source,
                    uploaded_by=request.user,
                    original_filename=name,
                    stored_name=stored_name,
                    sha256=sha256,
                    size_bytes=size,
                    log_type=data["log_type"],
                    timezone=data["timezone"],
                    assumed_year=data["assumed_year"],
                )
                IngestJob.objects.create(upload=upload)
                if created:
                    record(actions.SOURCE_CREATED, request=request._request, actor=request.user,
                           object_type="log_source", object_id=str(source.pk))  # fmt: skip
                record(
                    actions.UPLOAD_CREATED,
                    request=request._request,
                    actor=request.user,
                    object_type="upload",
                    object_id=str(upload.pk),
                    details={"filename": name, "size_bytes": size, "sha256": sha256},
                )
        except Exception as exc:
            storage.delete(stored_name)  # never leave an orphaned file behind
            if isinstance(exc, IntegrityError):
                raise ApiProblem(
                    409, "duplicate_upload", "This exact file was already uploaded."
                ) from None
            raise
        return Response(UploadSerializer(upload).data, status=status.HTTP_202_ACCEPTED)

    @staticmethod
    def _too_large():
        limit_mb = settings.SLA_MAX_UPLOAD_BYTES / (1024 * 1024)
        return ApiProblem(
            413, "file_too_large", f"The file is larger than the {limit_mb:g} MB limit."
        )

    def _check_declared_size(self, request):
        """Refuse before reading the body: Content-Length is required and bounded (SR-UP-01)."""
        declared = request.META.get("CONTENT_LENGTH", "")
        if not declared.isdigit():
            raise ApiProblem(411, "length_required", "The request must declare its size.")
        if int(declared) > settings.SLA_MAX_UPLOAD_BYTES + MULTIPART_OVERHEAD:
            raise self._too_large()


class UploadDetailView(RetrieveAPIView):
    permission_classes = [IsAnyRole]
    serializer_class = UploadSerializer
    queryset = Upload.objects.select_related("source", "uploaded_by")

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "detail": True}


class UploadFailuresView(ListAPIView):
    permission_classes = [IsAnyRole]
    serializer_class = FailureSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        if not Upload.objects.filter(pk=self.kwargs["pk"]).exists():
            raise ApiProblem(404, "not_found", "No such upload.")
        return ParseFailure.objects.filter(upload_id=self.kwargs["pk"]).order_by("line_no", "id")


class EventListView(ListAPIView):
    """Search events (every role may read). Filters and sorting: see event_search.py."""

    permission_classes = [IsAnyRole]
    serializer_class = EventListSerializer
    pagination_class = EventPagination

    def get_queryset(self):
        return search_events(parse_filters(self.request.query_params))


class EventDetailView(RetrieveAPIView):
    permission_classes = [IsAnyRole]
    serializer_class = EventDetailSerializer
    queryset = Event.objects.select_related("source", "upload")


class EventFacetsView(APIView):
    """Values for the search form's drop-downs (static lists plus the log sources)."""

    permission_classes = [IsAnyRole]

    def get(self, request):
        return Response(
            {
                "severities": [{"value": v, "label": label} for v, label in Severity.choices],
                "event_types": [
                    {"value": name, "category": category, "severity": severity}
                    for name, (category, severity) in sorted(EVENT_TYPES.items())
                ],
                "sources": list(LogSource.objects.order_by("name").values("id", "name")),
            }
        )
