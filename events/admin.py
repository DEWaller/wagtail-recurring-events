from django.contrib import admin
from .models import Label

@admin.register(Label)
class LabelAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Label model.

    This class customises the Django admin interface for the Label model by
    defining the following:
    - `list_display`: Specifies the fields ('key', 'value', 'locale') to display
        in the list view of the admin interface.
    - `list_filter`: Adds a filter sidebar for the 'locale' field to allow
        filtering of records by locale.
    - `search_fields`: Enables a search box in the admin interface to search
        records by 'key' and 'value' fields.
    """
    list_display = ('key', 'value', 'locale')
    list_filter = ('locale',)
    search_fields = ('key', 'value')
