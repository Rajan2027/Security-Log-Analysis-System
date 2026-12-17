from django.urls import path

from . import views

urlpatterns = [
    path("", views.EventListView.as_view(), name="event-list"),
    path("facets/", views.EventFacetsView.as_view(), name="event-facets"),
    path("<int:pk>/", views.EventDetailView.as_view(), name="event-detail"),
]
