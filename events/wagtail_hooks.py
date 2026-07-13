from django.conf import settings
from django.templatetags.static import static
from django.urls import path, reverse
from django.utils.html import format_html
from wagtail import hooks
from wagtail.snippets.models import register_snippet

from .views import run_ocr_on_image
from .viewsets import EventAreaViewSet, EventsCategoryViewSet, EventViewSet


register_snippet(EventsCategoryViewSet)
register_snippet(EventAreaViewSet)
register_snippet(EventViewSet)


@hooks.register("insert_editor_js")
def add_manual_ocr_button_script():
    if not getattr(settings, "WAGTAIL_EVENTS_ENABLE_OCR", False):
        return ""
    return format_html(
        '<script src="{}" data-events-ocr-url="{}"></script>',
        static("events/js/event-ocr.js"),
        reverse("events_run_ocr"),
    )


@hooks.register("register_admin_urls")
def register_admin_urls():
    if not getattr(settings, "WAGTAIL_EVENTS_ENABLE_OCR", False):
        return []
    return [
        path("events/run-ocr/", run_ocr_on_image, name="events_run_ocr"),
    ]
