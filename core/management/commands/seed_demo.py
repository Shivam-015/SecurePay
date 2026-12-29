"""`python manage.py seed_demo`: load the demo data on any operating system."""
import runpy

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Create the demo users, services and contracts (does nothing if they exist).'

    def handle(self, *args, **options):
        runpy.run_path(str(settings.BASE_DIR / 'scripts' / 'seed_demo.py'))
