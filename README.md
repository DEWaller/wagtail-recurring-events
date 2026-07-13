# Wagtail Recurring Events

A reusable Wagtail application for multilingual, multi-site events with recurring
dates, categories, areas, map display, and optional OCR/geolocation admin tools.

Please note: This package should not be used, as it is purely experimental.

## Installation

Install the package and the optional features required by the host project:

```bash
pip install wagtail-recurring-events[geo,ocr]
```

Add `events` before Wagtail's applications in `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    "events",
    # ...
    "wagtail.admin",
    "wagtail",
]
```

Mount the public detail URLs:

```python
path("", include(("events.urls", "events"), namespace="events")),
```

Run `python manage.py migrate`, then add `EventsBlock` to a host page's
`StreamField`:

```python
from events.blocks import EventsBlock

body = StreamField([("events", EventsBlock())])
```

## Settings

All settings are optional:

```python
WAGTAIL_EVENTS_DEFAULT_LOCATION = {"lat": 52.44, "lng": -3.67}
WAGTAIL_EVENTS_DEFAULT_ZOOM = 7
WAGTAIL_EVENTS_INCLUDE_LEAFLET_ASSETS = True
WAGTAIL_EVENTS_DETAIL_TEMPLATE = "events/event_detail.html"
WAGTAIL_EVENTS_OCR_LANGUAGE = "eng"
```

OCR requires the system `tesseract` executable and the language data selected by
`WAGTAIL_EVENTS_OCR_LANGUAGE`. Install the `geo` extra to use the enhanced map
widgets in the Wagtail editor; without it, ordinary text inputs are used.

Templates and static assets are namespaced under `events/`, so a host project can
override them without modifying this package.

## Development

From this repository, install the app in editable mode:

```bash
pip install -e ./packages/wagtail-recurring-events[geo,ocr]
```

Run its independent test project from the package directory:

```bash
DJANGO_SETTINGS_MODULE=tests.settings python -m django test events
```

Build distributable wheel and source archives with `python -m build`. The
distribution is released under the MIT licence; see `LICENSE`.
