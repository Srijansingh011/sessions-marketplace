import time

from botocore.exceptions import BotoCoreError, ClientError
from django.core.management.base import BaseCommand, CommandError

from apps.core.storage import get_storage


class Command(BaseCommand):
    help = "Wait for object storage, then create the bucket and its policy (safe to re-run)."

    def handle(self, *args, **options):
        for _ in range(30):
            try:
                get_storage().ensure_bucket()
            except (BotoCoreError, ClientError) as exc:
                error = exc
                time.sleep(1)
            else:
                self.stdout.write("Object storage ready.")
                return
        raise CommandError(f"Object storage is not reachable: {error}")
