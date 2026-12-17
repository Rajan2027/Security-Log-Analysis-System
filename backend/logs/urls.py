from django.urls import path

from . import views

urlpatterns = [
    path("", views.UploadListCreateView.as_view(), name="upload-list"),
    path("<int:pk>/", views.UploadDetailView.as_view(), name="upload-detail"),
    path("<int:pk>/failures/", views.UploadFailuresView.as_view(), name="upload-failures"),
]
