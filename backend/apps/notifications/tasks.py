from celery import shared_task

from .services import NotificationService


@shared_task(
    ignore_result=True, autoretry_for=(OSError,), retry_backoff=True, max_retries=5
)
def send_notification_email(notification_id):
    NotificationService().email(notification_id)
