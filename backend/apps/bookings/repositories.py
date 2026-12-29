from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.catalog.repositories import seat_filter

from .models import Booking


class BookingRepository:
    def _query(self):
        return Booking.objects.select_related(
            "session__creator", "user", "review", "reflection"
        ).prefetch_related("payments")

    def for_user(self, user, scope):
        now = timezone.now()
        active = Q(status__in=Booking.LIVE, session__ends_at__gt=now)
        query = self._query().filter(user=user)
        if scope == "active":
            return query.filter(active).order_by("session__starts_at")
        return query.exclude(active).order_by("-session__starts_at", "-id")

    def owned(self, booking_id, user):
        return self._query().filter(pk=booking_id, user=user).first()

    def for_creator(self, creator, session_id=None):
        query = self._query().filter(session__creator=creator)
        if session_id:
            query = query.filter(session_id=session_id)
        return query.exclude(status=Booking.Status.EXPIRED).order_by("-created_at", "-id")

    def live(self, user, session):
        return Booking.objects.filter(
            user=user, session=session, status__in=Booking.LIVE
        ).first()

    def live_session_ids(self, user):
        return Booking.objects.filter(user=user, status__in=Booking.LIVE).values("session_id")

    def confirmed_categories(self, user):
        return set(
            Booking.objects.filter(user=user, status=Booking.Status.CONFIRMED).values_list(
                "session__category", flat=True
            )
        )

    def seats_taken(self, session, exclude_id=None):
        query = Booking.objects.filter(seat_filter(), session=session)
        return query.exclude(pk=exclude_id).count() if exclude_id else query.count()

    def any_for(self, session):
        return Booking.objects.filter(session=session).exists()

    def lock(self, booking_id):
        return Booking.objects.select_for_update().get(pk=booking_id)

    def lock_live_for_session(self, session):
        return list(
            Booking.objects.select_for_update()
            .filter(session=session, status__in=Booking.LIVE)
            .order_by("pk")
        )

    def create(self, **fields):
        return Booking.objects.create(**fields)

    def set_status(self, booking, status):
        booking.status = status
        booking.hold_expires_at = None
        booking.save(update_fields=["status", "hold_expires_at", "updated_at"])
        return booking

    def expire_stale_holds(self, **filters):
        return Booking.objects.filter(
            status=Booking.Status.PENDING, hold_expires_at__lte=timezone.now(), **filters
        ).update(status=Booking.Status.EXPIRED, updated_at=timezone.now())

    def creator_totals(self, creator):
        return Booking.objects.filter(
            session__creator=creator, status=Booking.Status.CONFIRMED
        ).aggregate(
            bookings=Count("id"),
            guests=Count("user", distinct=True),
            revenue_paise=Sum("amount_paise", default=0),
        )
