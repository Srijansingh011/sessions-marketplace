"""What happens after a session: reviews, private reflections, favourites and totals."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.accounts.repositories import UserRepository
from apps.bookings.models import Booking
from apps.bookings.repositories import BookingRepository
from apps.core.exceptions import Conflict, DomainError, NotFound
from apps.notifications.services import NotificationService

from .repositories import (
    FavouriteRepository,
    JourneyRepository,
    ReflectionRepository,
    ReviewRepository,
)


class AfterSessionService:
    """Everything here needs a confirmed seat in a session that has finished."""

    def __init__(self, bookings=None, reviews=None, reflections=None):
        self.bookings = bookings or BookingRepository()
        self.reviews = reviews or ReviewRepository()
        self.reflections = reflections or ReflectionRepository()

    def review(self, user, booking_id, rating, comment):
        self.reviews.save(self._finished(user, booking_id), rating, comment)
        return self.bookings.owned(booking_id, user)

    def remove_review(self, user, booking_id):
        self.reviews.delete(self._finished(user, booking_id))
        return self.bookings.owned(booking_id, user)

    def reflect(self, user, booking_id, text):
        booking = self._finished(user, booking_id)
        if text:
            self.reflections.save(booking, text)
        else:
            self.reflections.delete(booking)
        return self.bookings.owned(booking_id, user)

    def _finished(self, user, booking_id):
        booking = self.bookings.owned(booking_id, user)
        if booking is None:
            raise NotFound("This booking does not exist.")
        if not booking.is_completed:
            raise Conflict("You can do this once you have attended the session.", "not_completed")
        return booking


class ReviewService:
    def __init__(self, reviews=None):
        self.reviews = reviews or ReviewRepository()

    def for_creator(self, creator_id):
        return self.reviews.for_creator(creator_id)

    def summary(self, creator_id):
        summary = self.reviews.summary(creator_id)
        average = summary["average"]
        return {"average": round(average, 1) if average else None, "count": summary["count"]}


class FavouriteService:
    def __init__(self, favourites=None, users=None):
        self.favourites = favourites or FavouriteRepository()
        self.users = users or UserRepository()

    def list(self, user):
        return self.favourites.creators(user)

    def add(self, user, creator_id):
        creator = self.users.by_id(creator_id)
        if creator is None or not creator.is_creator:
            raise NotFound("This teacher does not exist.")
        if creator.pk == user.pk:
            raise DomainError("You can't save yourself as a favourite.", "own_profile")
        self.favourites.add(user, creator)

    def remove(self, user, creator_id):
        self.favourites.remove(user, creator_id)


class JourneyService:
    def __init__(self, journey=None):
        self.journey = journey or JourneyRepository()

    def period(self, user, start, end):
        """Totals and sessions for one stretch of time, plus the totals since the start."""
        bookings = self.journey.activity(user, start, end)
        return {
            **self.journey.totals(bookings),
            "by_category": self.journey.by_category(bookings),
            "activity": bookings,
            "all_time": self.journey.totals(self.journey.completed(user)),
        }


class FollowUpService:
    """Asks people how a session was, once, shortly after it ends."""

    WINDOW = timedelta(days=1)  # after a long outage, don't ask about old sessions

    def __init__(self, journey=None, notifications=None):
        self.journey = journey or JourneyRepository()
        self.notifications = notifications or NotificationService()

    @transaction.atomic
    def send_due(self):
        # Rows another worker is already handling are skipped, so nobody is asked twice.
        due = list(
            self.journey.awaiting_nudge(timezone.now() - self.WINDOW)
            .select_related("user", "session")
            .select_for_update(of=("self",), skip_locked=True)[:200]
        )
        for booking in due:
            self.notifications.session_finished(booking.user, booking.session)
        Booking.objects.filter(pk__in=[b.pk for b in due]).update(follow_up_sent=True)
        return len(due)
