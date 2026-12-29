"""Booking rules.

Lock order is always session -> booking -> payment. Every path that changes a seat
takes the session lock first, so two people can't be sold the last seat.
"""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Session
from apps.catalog.repositories import SessionRepository
from apps.core.exceptions import Conflict, Forbidden, NotFound
from apps.payments.gateway import RazorpayGateway

from .models import Booking
from .repositories import BookingRepository


class BookingService:
    def __init__(self, bookings=None, sessions=None):
        self.bookings = bookings or BookingRepository()
        self.sessions = sessions or SessionRepository()

    def list(self, user, scope):
        self.bookings.expire_stale_holds(user=user)
        return self.bookings.for_user(user, scope)

    def get(self, user, booking_id):
        booking = self.bookings.owned(booking_id, user)
        if booking is None:
            raise NotFound("This booking does not exist.")
        return booking

    @transaction.atomic
    def book(self, user, session_id):
        """Reserve a seat. Free sessions confirm at once; paid ones hold the seat."""
        session = self.sessions.lock(session_id)
        if session is None or session.status == Session.Status.DRAFT:
            raise NotFound("This session does not exist.")
        if session.status == Session.Status.CANCELLED:
            raise Conflict("This session was cancelled.", "session_cancelled")
        if session.starts_at <= timezone.now():
            raise Conflict("This session has already started.", "already_started")
        if session.creator_id == user.pk:
            raise Forbidden("You can't book your own session.", "own_session")

        self.bookings.expire_stale_holds(user=user, session=session)
        existing = self.bookings.live(user, session)
        if existing:
            if existing.status == Booking.Status.CONFIRMED:
                raise Conflict("You already have a seat in this session.", "already_booked")
            return self.get(user, existing.pk)  # resume the unpaid booking

        if self.bookings.seats_taken(session) >= session.capacity:
            raise Conflict("This session is full.", "sold_out")

        free = session.price_paise == 0
        if not free:
            # Don't hold a seat that nobody is able to pay for.
            RazorpayGateway().ensure_configured()
        hold = timedelta(minutes=settings.BOOKING_HOLD_MINUTES)
        booking = self.bookings.create(
            user=user,
            session=session,
            amount_paise=session.price_paise,
            status=Booking.Status.CONFIRMED if free else Booking.Status.PENDING,
            hold_expires_at=None if free else timezone.now() + hold,
        )
        return self.get(user, booking.pk)

    def cancel(self, user, booking_id):
        """Free the seat; a paid booking is refunded in full."""
        from apps.payments.services import RefundService  # avoids an import cycle

        refunds = RefundService()
        session_id = self.get(user, booking_id).session_id
        with transaction.atomic():
            session = self.sessions.lock(session_id)
            booking = self.bookings.lock(booking_id)
            if booking.status not in Booking.LIVE:
                raise Conflict("This booking is no longer active.", "not_active")
            if session.starts_at <= timezone.now():
                raise Conflict("Sessions can't be cancelled after they start.", "already_started")
            self.bookings.set_status(booking, Booking.Status.CANCELLED)
            refunds.request(booking)
        refunds.process_pending(booking_id=booking_id)
        return self.get(user, booking_id)


class CreatorBookingService:
    def __init__(self, bookings=None, sessions=None):
        self.bookings = bookings or BookingRepository()
        self.sessions = sessions or SessionRepository()

    def list(self, creator, session_id=None):
        self.bookings.expire_stale_holds(session__creator=creator)
        return self.bookings.for_creator(creator, session_id)

    def overview(self, creator):
        upcoming = self.sessions.for_creator(creator).filter(
            status=Session.Status.PUBLISHED, starts_at__gt=timezone.now()
        )
        return {**self.bookings.creator_totals(creator), "upcoming_sessions": upcoming.count()}
