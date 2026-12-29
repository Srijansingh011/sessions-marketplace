from celery import shared_task

from .services import RefundService


@shared_task(ignore_result=True)
def retry_refunds():
    RefundService().process_pending()
