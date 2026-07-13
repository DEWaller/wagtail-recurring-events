from wagtail.models import Site


def site_for_request(request):
    """Return the Wagtail site associated with a request, if one exists."""
    return getattr(request, "site", None) or Site.find_for_request(request)


def filter_for_request_site(queryset, request):
    """Limit a queryset containing a ``site`` field to the request's site."""
    site = site_for_request(request)
    return queryset.filter(site=site) if site else queryset.none()
