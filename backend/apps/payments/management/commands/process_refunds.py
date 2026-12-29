from django.core.management.base import BaseCommand

from apps.payments.services import RefundService


class Command(BaseCommand):
    help = "Retry refunds that Razorpay did not accept the first time (safe to re-run)."

    def handle(self, *args, **options):
        self.stdout.write(f"Refunded {RefundService().process_pending()} payment(s).")
