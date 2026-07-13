from html.parser import HTMLParser

from django.db import migrations


class BrokenImageEmbedStripper(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if self._is_broken_image_embed(tag, attrs):
            return
        self.parts.append(self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        if self._is_broken_image_embed(tag, attrs):
            return
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")

    def handle_comment(self, data):
        self.parts.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.parts.append(f"<!{decl}>")

    def handle_pi(self, data):
        self.parts.append(f"<?{data}>")

    @staticmethod
    def _is_broken_image_embed(tag, attrs):
        if tag.lower() != "embed":
            return False

        attr_dict = {name.lower(): value for name, value in attrs}
        return attr_dict.get("embedtype") == "image" and not attr_dict.get("id")


def strip_broken_image_embeds(value):
    if not value:
        return value

    parser = BrokenImageEmbedStripper()
    parser.feed(str(value))
    parser.close()
    return "".join(parser.parts)


def forwards(apps, schema_editor):
    Event = apps.get_model("events", "Event")

    for event in Event.objects.exclude(description__isnull=True).iterator():
        cleaned_description = strip_broken_image_embeds(event.description)
        if cleaned_description != event.description:
            Event.objects.filter(pk=event.pk).update(description=cleaned_description)


class Migration(migrations.Migration):

    dependencies = [
        ("events", "0015_event_created_at_event_updated_at"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
