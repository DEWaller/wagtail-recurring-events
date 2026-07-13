from django.urls import path
from .views import event_detail

app_name = "events"

urlpatterns = [
    path(
        "<str:locale_code>/event-detail/<slug:slug>/",
        event_detail,
        name="event_detail",
    ),
    path(
        "<str:locale_code>/manylion-digwyddiad/<slug:slug>/",
        event_detail,
        name="manylion_digwyddiad",
    ),
]
