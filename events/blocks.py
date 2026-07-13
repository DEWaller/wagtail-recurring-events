import json
import math
from math import radians, cos, sin, asin, sqrt
from operator import attrgetter

from datetime import date

from django.conf import settings
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Min, Q
from django.utils.formats import date_format
from django.utils.dateparse import parse_date
from django.utils.translation import gettext


from wagtail import blocks
from wagtail.models import Locale
from wagtail.snippets.blocks import SnippetChooserBlock

from .models import Event, EventArea, EventsCategory, Label
from .utils import site_for_request


DEFAULT_LABELS = {
    "areas": "Areas",
    "end_date": "End date",
    "filter": "Filter",
    "location": "Location",
    "no_events_match_your_filters": "No events match your filters.",
    "no_upcoming_dates": "No upcoming dates",
    "past_events": "Past events",
    "reset": "Reset",
    "start_date": "Start date",
    "view_on_google_maps": "View on Google Maps",
}


def haversine(lat1, lon1, lat2, lon2):
    # Convert decimal degrees to radians
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # Haversine formula
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    r_miles = 3956  # Radius of Earth in miles
    r_km = 6371  # Radius of Earth in kilometers
    miles = math.ceil(c * r_miles)
    km = math.ceil(c * r_km)
    return miles, km  # return both miles and km


class EventsBlock(blocks.StructBlock):
    categories = blocks.ListBlock(
        SnippetChooserBlock(EventsCategory, required=False), required=False
    )

    @staticmethod
    def parse_wkt_point(wkt):
        import re

        match = re.search(r"POINT\(([-\d.]+) ([-\d.]+)\)", wkt)
        if match:
            lng = float(match.group(1))
            lat = float(match.group(2))
            return lat, lng
        return None

    def split_events_by_date(self, events_queryset):
        today = date.today()
        upcoming_events = []
        past_events = []

        for event in events_queryset:
            dates = event.date_instances.values_list("date", flat=True)
            if any(d >= today for d in dates):
                upcoming_events.append(event)
            else:
                past_events.append(event)

        # Ensure upcoming events are sorted by first_date
        upcoming_events.sort(
            key=attrgetter("first_date"), reverse=False
        )  # Optional: earliest upcoming event first
        # past_events.sort(key=attrgetter("first_date"), reverse=True)  # Optional: latest past event first
        past_events.sort(
            key=lambda e: e.first_date or date.min,  # push None values to the start
            reverse=True,
        )
        return upcoming_events, past_events

    def get_selected_categories(self, value):
        return [
            category for category in value.get("categories", []) if category is not None
        ]

    def get_filtered_events(
        self, categories, start_date, end_date, areas, locale, site
    ):
        events = (
            Event.objects.filter(archive=False, locale=locale, site=site)
            .prefetch_related("categories", "areas", "date_instances")
            .select_related("image")
        )

        if categories:
            events = events.filter(categories__in=categories)

        if areas:
            events = events.filter(areas__in=areas)

        if start_date or end_date:
            date_filter = Q()
            if start_date:
                date_filter &= Q(date_instances__date__gte=start_date)
            if end_date:
                date_filter &= Q(date_instances__date__lte=end_date)
            events = events.filter(date_filter)

        events = events.annotate(first_date=Min("date_instances__date")).order_by(
            "first_date"
        )

        # for event in events:
        #     print(f"Event: {event.title}, First Date: {event.first_date}")
        return events.distinct()

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context)
        request = context.get("request")
        current_locale = Locale.get_active()

        if not request:
            raise ValueError("Request object is missing in the context.")

        current_site = site_for_request(request)

        start_date = request.GET.get("start_date")
        end_date = request.GET.get("end_date")

        start_date = parse_date(start_date) if start_date else None
        end_date = parse_date(end_date) if end_date else None

        # Areas filtering
        area_ids = [int(a) for a in request.GET.getlist("areas") if a.isdigit()]
        selected_areas = EventArea.objects.filter(
            id__in=area_ids, locale=current_locale, site=current_site
        )

        selected_categories = self.get_selected_categories(value)

        all_filtered_events = self.get_filtered_events(
            categories=selected_categories,
            start_date=start_date,
            end_date=end_date,
            areas=selected_areas,
            locale=current_locale,
            site=current_site,
        )

        upcoming_events, past_events = self.split_events_by_date(all_filtered_events)

        # Build map data from full filtered events (not paginated)
        map_events = []
        for event in upcoming_events:  # Only include upcoming events on the map
            coords = (
                self.parse_wkt_point(event.geolocation) if event.geolocation else None
            )

            if coords:
                lat, lng = coords
                event.map_lat = lat
                event.map_lng = lng
                event_dates = list(event.date_instances.values_list("date", flat=True))

                map_events.append(
                    {
                        "title": event.title,
                        "description": str(event.description)
                        if event.description
                        else "",
                        "external_url": event.url_link if event.url_link else "",
                        "dates": ", ".join(
                            date_format(event_date, "j F Y")
                            for event_date in event_dates
                        ),
                        "location": event.location if event.location else "",
                        "areas": ", ".join(
                            area.name for area in event.areas.all()
                        ),
                        "lat": float(lat),
                        "lng": float(lng),
                    }
                )

        # paginated_events = paginate(request, filtered_events, per_page=12)
        paginated_events = Paginator(upcoming_events, 12).get_page(
            request.GET.get("page")
        )

        # Labels caching for better performance
        labels_cache_key = f"wagtail_events_labels_{current_locale.id}"
        labels_dict = cache.get(labels_cache_key)
        if labels_dict is None:
            labels_qs = Label.objects.filter(locale=current_locale)
            labels_dict = {
                key: gettext(default) for key, default in DEFAULT_LABELS.items()
            }
            labels_dict.update({label.key: label.value for label in labels_qs})
            cache.set(labels_cache_key, labels_dict, 60 * 60)

        map_events_json = json.dumps(map_events).replace("</", "<\\/")

        context.update(
            {
                "map_events": map_events,
                "map_events_json": map_events_json,
                "upcoming_events": paginated_events,
                "past_events": past_events,
                "start_date": start_date,
                "end_date": end_date,
                "categories": selected_categories,
                "areas": EventArea.objects.filter(
                    locale=current_locale, site=current_site
                ),
                "selected_areas": selected_areas,
                "labels": labels_dict,
                "events_default_location": getattr(
                    settings,
                    "WAGTAIL_EVENTS_DEFAULT_LOCATION",
                    getattr(
                        settings,
                        "GEO_WIDGET_DEFAULT_LOCATION",
                        {"lat": 51.5, "lng": -0.12},
                    ),
                ),
                "events_default_zoom": getattr(
                    settings,
                    "WAGTAIL_EVENTS_DEFAULT_ZOOM",
                    getattr(settings, "GEO_WIDGET_ZOOM", 7),
                ),
                "events_include_leaflet_assets": getattr(
                    settings, "WAGTAIL_EVENTS_INCLUDE_LEAFLET_ASSETS", True
                ),
            }
        )

        return context

    class Meta:
        icon = "date"
        label = "Events block"
        template = "events/blocks/events.html"


class EventsPageBlock(blocks.StreamBlock):
    paragraph = blocks.RichTextBlock(
        features=[
            "bold",
            "italic",
            "h3",
            "h4",
            "ol",
            "ul",
            "link",
            "document-link",
            "image",
            "blockquote",
            "text_centre",
        ]
    )

    events = EventsBlock()
