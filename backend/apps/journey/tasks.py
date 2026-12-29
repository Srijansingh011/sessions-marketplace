from celery import shared_task

from .services import FollowUpService


@shared_task(ignore_result=True)
def send_follow_ups():
    FollowUpService().send_due()
