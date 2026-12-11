from django.urls import path

from . import views

urlpatterns = [
    path("health/live/", views.liveness, name="liveness"),
]
