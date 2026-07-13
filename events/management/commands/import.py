import csv
from django.core.management.base import BaseCommand
from events.models import EventArea
from wagtail.models import Locale, Site


class Command(BaseCommand):
    help = 'Import EventArea data from a CSV file'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file')
        parser.add_argument(
            "--site-id",
            type=int,
            help="Wagtail Site ID (defaults to the default site)",
        )

    def handle(self, *args, **kwargs):
        csv_file_path = kwargs['csv_file']
        site = (
            Site.objects.filter(pk=kwargs.get("site_id")).first()
            if kwargs.get("site_id")
            else Site.objects.filter(is_default_site=True).first()
        )
        if not site:
            self.stderr.write(self.style.ERROR("No Wagtail site was found."))
            return

        with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            count_created = 0
            count_skipped = 0

            for row in reader:
                locale_id = int(row['locale_id'])
                name = row['name'].strip()
                description = row['description'].strip() if row['description'] else ''
                locale = Locale.objects.get(id=locale_id)

                if not EventArea.objects.filter(
                    name=name, locale=locale, site=site
                ).exists():
                    EventArea.objects.create(
                        name=name,
                        description=description,
                        locale=locale,
                        site=site,
                    )
                    self.stdout.write(self.style.SUCCESS(f"Imported: {name} (Locale: {locale_id})"))
                    count_created += 1
                else:
                    self.stdout.write(self.style.WARNING(f"Skipped duplicate: {name} (Locale: {locale_id})"))
                    count_skipped += 1

            self.stdout.write(self.style.SUCCESS(f"Import completed: {count_created} created, {count_skipped} skipped."))
