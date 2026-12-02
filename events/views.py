import logging

from django.conf import settings
from django.http import Http404, JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render

from wagtail.models import Locale
from wagtail.images import get_image_model

from .models import Event
from .utils import site_for_request


logger = logging.getLogger(__name__)


@staff_member_required
def run_ocr_on_image(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST method required"}, status=405)

    image_id = request.POST.get("image_id")
    if not image_id:
        return JsonResponse({"error": "Missing image_id"}, status=400)

    try:
        import pytesseract
        from PIL import Image as PilImage
    except ImportError:
        return JsonResponse(
            {"error": "OCR dependencies are not installed"}, status=501
        )

    try:
        image_model = get_image_model()
        image = image_model.objects.get(id=image_id)
        with image.file.open("rb") as image_file:
            pil_image = PilImage.open(image_file).convert("L")
            text = pytesseract.image_to_string(
                pil_image,
                lang=getattr(settings, "WAGTAIL_EVENTS_OCR_LANGUAGE", "eng"),
            )
        return JsonResponse({"text": text})
    except image_model.DoesNotExist:
        return JsonResponse({"error": "Image not found"}, status=404)
    except Exception as error:
        return JsonResponse({"error": str(error)}, status=500)

def event_detail(request, locale_code, slug):
    try:
        locale = Locale.objects.get(language_code=locale_code)
    except Locale.DoesNotExist:
        raise Http404("Locale not found")

    site = site_for_request(request)
    # Prefer active events, then the lowest ID for stable legacy URL resolution.
    matches = Event.objects.filter(slug=slug, locale=locale, site=site).order_by(
        "archive", "pk"
    )
    event = matches.first()
    if event is None:
        raise Http404("Event not found")

    matching_ids = list(matches.values_list("pk", flat=True))
    if len(matching_ids) > 1:
        logger.warning(
            "Duplicate event URL: site_id=%s locale=%s slug=%s "
            "matching_ids=%s selected_id=%s",
            site.pk if site else None,
            locale_code,
            slug,
            matching_ids,
            event.pk,
        )
    event.map_lat, event.map_lng = event.get_lat_lon()

    related_events = Event.objects.filter(
        categories__in=event.categories.all(),
        archive=False,
        locale=locale,
        site=site,
    ).exclude(id=event.id).distinct().order_by("title")[:3]

    return render(
        request,
        getattr(
            settings,
            "WAGTAIL_EVENTS_DETAIL_TEMPLATE",
            "events/event_detail.html",
        ),
        {
            "event": event,
            "related_events": related_events,
        },
    )
