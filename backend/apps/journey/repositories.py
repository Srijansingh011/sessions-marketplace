from django.db.models import Avg, Count, F, Q, Sum
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import Booking

from .models import Favourite, Reflection, Review


class JourneyRepository:
    def completed(self, user):
        """Sessions this person had a seat in and that have finished."""
        return Booking.objects.filter(
            user=user, status=Booking.Status.CONFIRMED, session__ends_at__lte=timezone.now()
        )

    def activity(self, user, start, end):
        return (
            self.completed(user)
            .filter(session__starts_at__gte=start, session__starts_at__lt=end)
            .select_related("session__creator", "review", "reflection")
            .prefetch_related("payments")
            .order_by("-session__starts_at", "-id")
        )

    def totals(self, bookings):
        return bookings.aggregate(
            sessions=Count("id"),
            minutes=Sum("session__duration_minutes", default=0),
            teachers=Count("session__creator", distinct=True),
        )

    def by_category(self, bookings):
        return list(
            bookings.order_by()
            .values("session__category")
            .annotate(sessions=Count("id"), minutes=Sum("session__duration_minutes"))
            .order_by("-minutes", "session__category")
            .values("sessions", "minutes", category=F("session__category"))
        )

    def awaiting_nudge(self, since):
        """Finished sessions nobody has been asked about yet."""
        return Booking.objects.filter(
            status=Booking.Status.CONFIRMED,
            follow_up_sent=False,
            session__ends_at__lte=timezone.now(),
            session__ends_at__gte=since,
        )


class ReviewRepository:
    def save(self, booking, rating, comment):
        return Review.objects.update_or_create(
            booking=booking, defaults={"rating": rating, "comment": comment}
        )[0]

    def delete(self, booking):
        Review.objects.filter(booking=booking).delete()

    def for_creator(self, creator_id):
        return (
            Review.objects.filter(booking__session__creator_id=creator_id)
            .select_related("booking__user", "booking__session")
            .order_by("-created_at", "-id")
        )

    def summary(self, creator_id):
        return self.for_creator(creator_id).aggregate(average=Avg("rating"), count=Count("id"))


class ReflectionRepository:
    def save(self, booking, text):
        return Reflection.objects.update_or_create(booking=booking, defaults={"text": text})[0]

    def delete(self, booking):
        Reflection.objects.filter(booking=booking).delete()


class FavouriteRepository:
    def creators(self, user):
        upcoming = Q(sessions__status="published", sessions__starts_at__gt=timezone.now())
        return (
            User.objects.filter(favourited_by__user=user)
            .annotate(upcoming_sessions=Count("sessions", filter=upcoming, distinct=True))
            .order_by("name", "id")
        )

    def creator_ids(self, user):
        return set(Favourite.objects.filter(user=user).values_list("creator_id", flat=True))

    def add(self, user, creator):
        Favourite.objects.get_or_create(user=user, creator=creator)

    def remove(self, user, creator_id):
        Favourite.objects.filter(user=user, creator_id=creator_id).delete()
