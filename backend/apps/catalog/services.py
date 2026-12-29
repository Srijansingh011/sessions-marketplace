from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.bookings.repositories import BookingRepository
from apps.core.exceptions import Conflict, DomainError, NotFound
from apps.core.images import ImageService
from apps.journey.repositories import FavouriteRepository
from apps.notifications.services import NotificationService
from apps.waitlist.services import WaitlistService

from .models import Session
from .recommendations import rank
from .repositories import SessionRepository


class CatalogService:
    """What visitors can see."""

    def __init__(self, sessions=None):
        self.sessions = sessions or SessionRepository()

    def search(self, **filters):
        return self.sessions.search(**filters)

    def get(self, session_id):
        session = self.sessions.visible(session_id)
        if session is None:
            raise NotFound("This session does not exist.")
        return session


class RecommendationService:
    """Sessions picked for one person from their interests and past bookings."""

    CANDIDATES = 200  # soonest first, which keeps the ranking quick on a large catalog

    def __init__(self, sessions=None, bookings=None, favourites=None):
        self.sessions = sessions or SessionRepository()
        self.bookings = bookings or BookingRepository()
        self.favourites = favourites or FavouriteRepository()

    def for_user(self, user, limit=3):
        booked_categories = self.bookings.confirmed_categories(user)
        favourites = self.favourites.creator_ids(user)
        if not user.interests and not booked_categories and not favourites:
            return []
        candidates = self.sessions.open_to(user, self.bookings.live_session_ids(user))
        ranked = rank(
            candidates[: self.CANDIDATES], user.interests or [], booked_categories, favourites
        )
        return ranked[:limit]


class SessionService:
    """What creators can do with their own sessions."""

    def __init__(self, sessions=None, bookings=None, images=None):
        self.sessions = sessions or SessionRepository()
        self.bookings = bookings or BookingRepository()
        self._images = images

    @property
    def images(self):
        return self._images or ImageService()

    def list(self, creator):
        return self.sessions.for_creator(creator)

    def get(self, creator, session_id):
        session = self.sessions.owned(session_id, creator)
        if session is None:
            # 404 rather than 403, so ids of other people's drafts don't leak.
            raise NotFound("This session does not exist.")
        return session

    def create(self, creator, **fields):
        self._check_start(fields["starts_at"])
        session = self.sessions.create(creator=creator, **fields, ends_at=self._end(**fields))
        return self.get(creator, session.pk)

    @transaction.atomic
    def update(self, creator, session_id, **fields):
        session = self._lock_owned(creator, session_id)
        self._check_editable(session)
        starts_at = fields.get("starts_at", session.starts_at)
        duration = fields.get("duration_minutes", session.duration_minutes)
        self._check_start(starts_at)
        waitlist = WaitlistService()
        seats_taken = waitlist.reserved(session)
        if fields.get("capacity", session.capacity) < seats_taken:
            raise Conflict(f"{seats_taken} seats are already booked or offered.", "capacity_too_low")
        if fields.get("status") == Session.Status.DRAFT and self.bookings.any_for(session):
            raise Conflict("A session with bookings can't go back to draft.", "has_bookings")
        fields["ends_at"] = self._end(starts_at, duration)
        self.sessions.update(session, **fields)
        waitlist.fill(session)  # extra seats go to the people already waiting
        return self.get(creator, session_id)

    def set_cover(self, creator, session_id, upload):
        session = self.get(creator, session_id)
        self._check_editable(session)
        key = self.images.replace(session.cover_key, upload, "covers", 1600)
        self.sessions.update(session, cover_key=key)
        return self.get(creator, session_id)

    @transaction.atomic
    def delete(self, creator, session_id):
        session = self._lock_owned(creator, session_id)
        if self.bookings.any_for(session):
            raise Conflict("This session has bookings. Cancel it instead.", "has_bookings")
        cover_key = session.cover_key
        self.sessions.delete(session)
        transaction.on_commit(lambda: self.images.remove(cover_key) if cover_key else None)

    def cancel(self, creator, session_id):
        """Cancel the session, release every booking and refund whoever paid."""
        from apps.payments.services import RefundService  # avoids an import cycle

        refunds = RefundService()
        with transaction.atomic():
            session = self._lock_owned(creator, session_id)
            if session.status != Session.Status.PUBLISHED:
                raise Conflict("Only published sessions can be cancelled.", "not_published")
            if session.starts_at <= timezone.now():
                raise Conflict("This session has already started.", "already_started")
            self.sessions.update(session, status=Session.Status.CANCELLED)
            for booking in self.bookings.lock_live_for_session(session):
                paid = booking.status == "confirmed" and booking.amount_paise > 0
                self.bookings.set_status(booking, "cancelled")
                refunds.request(booking)
                NotificationService().session_cancelled(booking.user, session, refunded=paid)
            WaitlistService().fill(session)  # closes the line and tells everyone in it
        refunds.process_pending(session_id=session_id)
        return self.get(creator, session_id)

    def _lock_owned(self, creator, session_id):
        session = self.sessions.lock(session_id)
        if session is None or session.creator_id != creator.pk:
            raise NotFound("This session does not exist.")
        return session

    @staticmethod
    def _end(starts_at, duration_minutes, **_):
        return starts_at + timedelta(minutes=duration_minutes)

    @staticmethod
    def _check_start(starts_at):
        if starts_at <= timezone.now():
            raise DomainError("Choose a start time in the future.", "starts_in_past")

    @staticmethod
    def _check_editable(session):
        if session.status == Session.Status.CANCELLED:
            raise Conflict("Cancelled sessions can't be changed.", "session_cancelled")
        if session.status == Session.Status.PUBLISHED and session.starts_at <= timezone.now():
            raise Conflict("Sessions that have started can't be changed.", "already_started")
