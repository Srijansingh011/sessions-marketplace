from celery import shared_task

from .services import WaitlistService


@shared_task(ignore_result=True)
def sweep_waitlists():
    WaitlistService().sweep()
