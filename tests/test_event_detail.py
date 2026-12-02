from django.test import TestCase
from wagtail.models import Locale, Site

from events.models import Event


class EventDetailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.get(is_default_site=True)
        cls.locale = Locale.objects.get(language_code="en")

    def event(self, **overrides):
        values = dict(title="Test event", slug="test-event", site=self.site,
                      locale=self.locale)
        values.update(overrides)
        return Event.objects.create(**values)

    def get_detail(self, language="en"):
        return self.client.get(f"/{language}/event-detail/test-event/")

    def test_missing_event_returns_404(self):
        self.assertEqual(self.get_detail().status_code, 404)

    def test_missing_locale_returns_404(self):
        self.assertEqual(self.get_detail("zz").status_code, 404)

    def test_single_event_renders_without_warning(self):
        event = self.event()
        with self.assertNoLogs("events.views", level="WARNING"):
            response = self.get_detail()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["event"].pk, event.pk)

    def test_duplicate_active_events_choose_lowest_id_and_log_ids(self):
        first = self.event()
        second = self.event(title="Second event")
        with self.assertLogs("events.views", level="WARNING") as logs:
            response = self.get_detail()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["event"].pk, first.pk)
        self.assertIn(f"matching_ids={[first.pk, second.pk]}", logs.output[0])
        self.assertIn(f"selected_id={first.pk}", logs.output[0])

    def test_active_event_preferred_over_older_archived_event(self):
        self.event(archive=True)
        active = self.event()
        with self.assertLogs("events.views", level="WARNING"):
            response = self.get_detail()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["event"].pk, active.pk)

    def test_archived_duplicates_remain_accessible(self):
        first = self.event(archive=True)
        self.event(archive=True)
        with self.assertLogs("events.views", level="WARNING"):
            response = self.get_detail()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["event"].pk, first.pk)

    def test_other_sites_and_locales_do_not_count_as_duplicates(self):
        event = self.event()
        welsh = Locale.objects.create(language_code="cy")
        self.event(locale=welsh)
        other_site = Site.objects.create(hostname="other.example", root_page=self.site.root_page)
        self.event(site=other_site)
        with self.assertNoLogs("events.views", level="WARNING"):
            response = self.get_detail()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["event"].pk, event.pk)
