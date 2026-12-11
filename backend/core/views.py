from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET", "HEAD"])
@permission_classes([AllowAny])
def liveness(request):
    """Process liveness only. It does NOT check the database or any dependency;
    real health indicators are measured and added later (FR-DASH-04)."""
    return Response({"status": "ok"})
