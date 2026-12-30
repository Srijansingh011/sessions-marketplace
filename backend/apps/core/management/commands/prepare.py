import os

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Get the database, storage and demo data ready. One process, so small servers start faster."

    def handle(self, *args, **options):
        call_command("migrate", interactive=False)
        call_command("init_storage")
        if os.environ.get("SEED_DEMO_DATA") == "true":
            call_command("seed_demo")
