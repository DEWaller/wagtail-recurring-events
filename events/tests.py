from datetime import date

from django.template.loader import get_template
from django.test import SimpleTestCase, TransactionTestCase
from django.urls import reverse

from wagtail.admin.rich_text.converters.contentstate import ContentstateConverter
from wagtail.models import Locale, Site

from .rich_text import strip_broken_image_embeds
from .models import Event, EventDate


class RichTextSanitizerTests(SimpleTestCase):
    def test_strips_image_embed_without_id(self):
        html = (
            "<p>Before</p>"
            '<embed embedtype="image" alt="Missing image" format="fullwidth"/>'
            "<p>After</p>"
        )

        cleaned = strip_broken_image_embeds(html)

        self.assertEqual(cleaned, "<p>Before</p><p>After</p>")

    def test_preserves_non_image_embeds(self):
        html = '<embed embedtype="media" url="https://example.com/video"/>'

        self.assertEqual(strip_broken_image_embeds(html), html)

    def test_cleaned_html_can_be_loaded_by_draftail_image_feature(self):
        html = (
            "<p>Before</p>"
            '<embed embedtype="image" alt="Missing image" format="fullwidth"/>'
            "<p>After</p>"
        )
        cleaned = strip_broken_image_embeds(html)

        ContentstateConverter(features=["image"]).from_database_format(cleaned)


class EventModelTests(SimpleTestCase):
    def test_parses_stored_point(self):
        event = Event(geolocation="SRID=4326;POINT(-3.67 52.44)")

        self.assertEqual(event.get_lat_lon(), (52.44, -3.67))

    def test_generates_recurring_dates(self):
        event_date = EventDate(
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 3),
            frequency=EventDate.DAILY,
        )

        self.assertEqual(
            [value.date() for value in event_date.generate_dates()],
            [date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)],
        )


class PackageIntegrationTests(SimpleTestCase):
    def test_namespaced_template_is_packaged(self):
        self.assertIsNotNone(get_template("events/blocks/events.html"))

    def test_detail_url_is_namespaced(self):
        self.assertEqual(
            reverse(
                "events:event_detail",
                kwargs={"locale_code": "en", "slug": "example"},
            ),
            "/en/event-detail/example/",
        )


class EventPersistenceTests(TransactionTestCase):
    def test_event_can_be_created_in_autocommit_mode(self):
        locale = Locale.objects.get(language_code="en")
        site = Site.objects.filter(is_default_site=True).first()

        event = Event.objects.create(
            title="Portable event",
            slug="portable-event",
            locale=locale,
            site=site,
        )

        self.assertIsNotNone(event.pk)
        self.assertFalse(event.date_instances.exists())
