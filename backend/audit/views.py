from rest_framework.generics import ListAPIView

from accounts.permissions import IsAdmin
from core.pagination import StandardPagination

from .models import AuditRecord
from .serializers import AuditFilterSerializer, AuditRecordSerializer


class AuditListView(ListAPIView):
    """Admin-only, read-only view of the audit trail."""

    permission_classes = [IsAdmin]
    serializer_class = AuditRecordSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        params = self.request.query_params
        flt = AuditFilterSerializer(
            data={("from_" if k == "from" else k): v for k, v in params.items()
                  if k in {"action", "actor", "from", "to"}}
        )  # fmt: skip
        flt.is_valid(raise_exception=True)
        data = flt.validated_data
        qs = AuditRecord.objects.all()
        if "action" in data:
            qs = qs.filter(action=data["action"])
        if "actor" in data:
            qs = qs.filter(actor_username__iexact=data["actor"])
        if "from_" in data:
            qs = qs.filter(at__gte=data["from_"])
        if "to" in data:
            qs = qs.filter(at__lte=data["to"])
        return qs
