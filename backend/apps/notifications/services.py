"""In-app notifications, each also sent by email from the background worker."""

import logging
from math import ceil

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import Notification
from .repositories import NotificationRepository

logger = logging.getLogger(__name__)
Kind = Notification.Kind


class NotificationService:
    def __init__(self, notifications=None):
        self.notifications = notifications or NotificationRepository()

    def seat_offered(self, user, session, expires_at):
        minutes = max(1, ceil((expires_at - timezone.now()).total_seconds() / 60))
        time_left = "1 minute" if minutes == 1 else f"{minutes} minutes"
        self._send(
            user,
            session,
            Kind.SEAT_OFFERED,
            f"A seat opened in {session.title}",
            f"It is yours for the next {time_left}. After that it goes to the next person.",
        )

    def offer_missed(self, user, session):
        self._send(
            user,
            session,
            Kind.OFFER_MISSED,
            f"Your offer for {session.title} ran out",
            "The seat went to the next person. You can join the waitlist again.",
        )

    def session_cancelled(self, user, session, refunded):
        self._send(
            user,
            session,
            Kind.SESSION_CANCELLED,
            f"{session.title} was cancelled",
            "Your payment is being refunded in full." if refunded else "The teacher cancelled it.",
        )

    def session_finished(self, user, session):
        self._send(
            user,
            session,
            Kind.SESSION_FINISHED,
            f"How was {session.title}?",
            "Rate it, leave a review or write a private reflection in My Wellness Journey.",
        )

    def feed(self, user):
        return self.notifications.recent(user), self.notifications.unread_count(user)

    def mark_read(self, user, up_to):
        self.notifications.mark_read(user, up_to)

    def email(self, notification_id):
        note = self.notifications.by_id(notification_id)
        if note is None:
            return
        finished = note.kind == Kind.SESSION_FINISHED
        page = "journey" if finished else f"sessions/{note.session_id}"
        link = f"{settings.PUBLIC_URL}/{page}"
        send_mail(
            note.title,
            f"Namaste {note.user.name},\n\n{note.body}\n\n{link}\n\nPrahar",
            settings.DEFAULT_FROM_EMAIL,
            [note.user.email],
        )

    def _send(self, user, session, kind, title, body):
        note = self.notifications.create(
            user=user, session=session, kind=kind, title=title, body=body
        )
        # Queue the email only once the change is really saved.
        transaction.on_commit(lambda: self._queue_email(note.pk))

    @staticmethod
    def _queue_email(notification_id):
        from .tasks import send_notification_email  # avoids an import cycle

        try:
            send_notification_email.apply_async((notification_id,), retry=False)
        except Exception:  # Redis is down: the in-app notification is already saved.
            logger.exception("Could not queue the email for notification %s", notification_id)
