from django.db.models import Count, F, Q
from django.db.models.functions import ExtractHour
from django.utils import timezone

from .models import Session

SORTS = {
    "soonest": ("starts_at", "id"),
    "price_low": ("price_paise", "starts_at", "id"),
    "price_high": ("-price_paise", "starts_at", "id"),
}


def seat_filter(prefix=""):
    """Bookings that occupy a seat: confirmed, or awaiting payment within the hold."""
    return Q(**{f"{prefix}status": "confirmed"}) | Q(
        **{f"{prefix}status": "pending", f"{prefix}hold_expires_at__gt": timezone.now()}
    )


def offer_filter(prefix=""):
    """Waitlist offers that can still be claimed. Each one keeps a seat aside."""
    return Q(**{f"{prefix}status": "offered", f"{prefix}offer_expires_at__gt": timezone.now()})


class SessionRepository:
    def annotated(self):
        # distinct, because joining two lists would otherwise count each row many times.
        line = "waitlist_entries"
        return Session.objects.annotate(
            seats_taken=Count("bookings", filter=seat_filter("bookings__"), distinct=True),
            seats_offered=Count(line, filter=offer_filter(f"{line}__"), distinct=True),
            waitlist_size=Count(line, filter=Q(**{f"{line}__status": "waiting"}), distinct=True),
        )

    def _query(self):
        return self.annotated().select_related("creator")

    def search(
        self, *, q="", category="", price="", sort="soonest", creator=None, prahar=None, tz=None
    ):
        query = self._query().filter(
            status=Session.Status.PUBLISHED, starts_at__gt=timezone.now()
        )
        if q:
            query = query.filter(
                Q(title__icontains=q) | Q(summary__icontains=q) | Q(creator__name__icontains=q)
            )
        if creator:
            query = query.filter(creator_id=creator)
        if category:
            query = query.filter(category=category)
        if prahar:
            # Eight watches of three hours, the first one starting at 6 am where the visitor is.
            first = 6 + 3 * (prahar - 1)
            query = query.annotate(hour=ExtractHour("starts_at", tzinfo=tz)).filter(
                hour__in=[(first + step) % 24 for step in range(3)]
            )
        if price == "free":
            query = query.filter(price_paise=0)
        elif price == "paid":
            query = query.filter(price_paise__gt=0)
        return query.order_by(*SORTS[sort])

    def open_to(self, user, booked_ids):
        """Upcoming sessions this person could book: not theirs, not full, not booked yet."""
        return (
            self.search()
            .filter(capacity__gt=F("seats_taken") + F("seats_offered") + F("waitlist_size"))
            .exclude(creator=user)
            .exclude(pk__in=booked_ids)
        )

    def visible(self, session_id):
        """Published or cancelled: people who booked can still open a cancelled session."""
        return self._query().filter(pk=session_id).exclude(status=Session.Status.DRAFT).first()

    def for_creator(self, creator):
        return self._query().filter(creator=creator).order_by("-starts_at", "-id")

    def owned(self, session_id, creator):
        return self._query().filter(pk=session_id, creator=creator).first()

    def lock(self, session_id):
        """Row lock that serialises every seat change for one session."""
        return Session.objects.select_for_update().filter(pk=session_id).first()

    def create(self, **fields):
        return Session.objects.create(**fields)

    def update(self, session, **fields):
        for name, value in fields.items():
            setattr(session, name, value)
        session.save(update_fields=[*fields, "updated_at"])
        return session

    def delete(self, session):
        session.delete()
