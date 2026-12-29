"""The line for full sessions.

A freed seat is offered to the next person in the same transaction that frees it, and an
open offer counts as a taken seat, so nobody can slip in between. PostgreSQL holds the
whole queue: if Redis or the worker stops, offers pause but no place in line is lost.
"""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.bookings.repositories import BookingRepository
from apps.bookings.rules import check_open_to
from apps.catalog.models import Session
from apps.catalog.repositories import SessionRepository
from apps.core.exceptions import Conflict, NotFound
from apps.notifications.services import NotificationService

from .models import WaitlistEntry
from .repositories import WaitlistRepository

Status = WaitlistEntry.Status


class WaitlistService:
    def __init__(self, entries=None, bookings=None, sessions=None, notifications=None):
        self.entries = entries or WaitlistRepository()
        self.bookings = bookings or BookingRepository()
        self.sessions = sessions or SessionRepository()
        self.notifications = notifications or NotificationService()

    # --- What people do ---

    def list(self, user):
        return self.entries.for_user(user)

    @transaction.atomic
    def join(self, user, session_id):
        session = self.sessions.lock(session_id)
        check_open_to(session, user)
        self.fill(session)
        if self.bookings.live(user, session):
            raise Conflict("You already have a seat in this session.", "already_booked")
        entry = self.entries.live(user, session)
        if entry is None:
            if self.has_room(session):
                raise Conflict("There are seats left. You can book now.", "seats_available")
            entry = self.entries.create(user, session)
        return self.entries.for_user(user).get(pk=entry.pk)

    @transaction.atomic
    def leave(self, user, session_id):
        session = self.sessions.lock(session_id)
        entry = session and self.entries.live(user, session)
        if not entry:
            raise NotFound("You are not on this waitlist.")
        self.entries.set_status(entry, Status.LEFT)
        self.fill(session)  # they may have been holding an offer

    # --- Used by other services. The caller must hold the session's row lock. ---

    def has_room(self, session):
        """Whether someone outside the line may book: waiting people come first."""
        spoken_for = self.reserved(session) + self.entries.waiting(session).count()
        return spoken_for < session.capacity

    def reserved(self, session):
        return self.bookings.seats_taken(session) + self.entries.open_offers(session)

    def claim(self, user, session):
        """Use up this person's offer. True if they had one that is still open."""
        entry = self.entries.offer_for(user, session)
        if entry is None:
            return False
        self.entries.set_status(entry, Status.CLAIMED)
        return True

    def fill(self, session):
        """Retire offers that ran out, then offer every free seat to the next in line."""
        now = timezone.now()
        if session.status != Session.Status.PUBLISHED or session.starts_at <= now:
            self._close(session)
            return
        self.bookings.expire_stale_holds(session=session)
        for entry in self.entries.overdue_offers(session):
            self.entries.set_status(entry, Status.MISSED)
            self.notifications.offer_missed(entry.user, session)

        free = session.capacity - self.reserved(session)
        if free <= 0:
            return
        window = timedelta(minutes=settings.WAITLIST_OFFER_MINUTES)
        expires_at = min(now + window, session.starts_at)
        for entry in self.entries.waiting(session).filter(user__is_active=True)[:free]:
            self.entries.set_status(entry, Status.OFFERED, expires_at)
            self.notifications.seat_offered(entry.user, session, expires_at)

    def _close(self, session):
        for entry in self.entries.live_for_session(session):
            self.entries.set_status(entry, Status.CLOSED)
            if session.status == Session.Status.CANCELLED:
                self.notifications.session_cancelled(entry.user, session, refunded=False)

    # --- What the background worker does ---

    def sweep(self):
        """Move every stalled line forward. Safe to run at any time, even twice at once."""
        session_ids = self.entries.sessions_needing_attention()
        for session_id in session_ids:
            with transaction.atomic():
                self.fill(self.sessions.lock(session_id))
        return len(session_ids)
