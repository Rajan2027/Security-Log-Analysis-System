from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("core.urls")),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/audit/", include("audit.urls")),
    path("api/v1/uploads/", include("logs.urls")),
    path("api/v1/events/", include("logs.event_urls")),
]
