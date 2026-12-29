from django.db.models import Count, F, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.catalog.models import Session
from apps.catalog.repositories import SessionRepository, offer_filter

from .models import WaitlistEntry

Status = WaitlistEntry.Status


class WaitlistRepository:
    def for_user(self, user):
        """Live entries with `position`. Offers that just ran out are left for the sweep."""
        ahead = (
            WaitlistEntry.objects.filter(
                session=OuterRef("session"), status=Status.WAITING, pk__lt=OuterRef("pk")
            )
            .order_by()
            .values("session")
            .annotate(total=Count("pk"))
            .values("total")
        )
        return (
            WaitlistEntry.objects.select_related("session__creator")
            .filter(Q(status=Status.WAITING) | offer_filter(), user=user)
            .annotate(position=Coalesce(Subquery(ahead), 0) + 1)
            .order_by("session__starts_at", "pk")
        )

    def live(self, user, session):
        return WaitlistEntry.objects.filter(
            user=user, session=session, status__in=WaitlistEntry.LIVE
        ).first()

    def offer_for(self, user, session):
        return WaitlistEntry.objects.filter(offer_filter(), user=user, session=session).first()

    def open_offers(self, session, exclude_user=None):
        query = WaitlistEntry.objects.filter(offer_filter(), session=session)
        return query.exclude(user=exclude_user).count() if exclude_user else query.count()

    def waiting(self, session):
        return WaitlistEntry.objects.select_related("user").filter(
            session=session, status=Status.WAITING
        )

    def overdue_offers(self, session):
        return WaitlistEntry.objects.select_related("user").filter(
            session=session, status=Status.OFFERED, offer_expires_at__lte=timezone.now()
        )

    def live_for_session(self, session):
        return WaitlistEntry.objects.select_related("user").filter(
            session=session, status__in=WaitlistEntry.LIVE
        )

    def create(self, user, session):
        return WaitlistEntry.objects.create(user=user, session=session)

    def set_status(self, entry, status, offer_expires_at=None):
        entry.status = status
        entry.offer_expires_at = offer_expires_at
        entry.save(update_fields=["status", "offer_expires_at", "updated_at"])
        return entry

    def sessions_needing_attention(self):
        """Sessions where an offer ran out, a seat is free for someone, or time is up."""
        now = timezone.now()
        entries = WaitlistEntry.objects.filter(status__in=WaitlistEntry.LIVE).filter(
            Q(status=Status.OFFERED, offer_expires_at__lte=now)
            | Q(session__starts_at__lte=now)
            | ~Q(session__status=Session.Status.PUBLISHED)
        )
        seat_free = SessionRepository().annotated().filter(
            waitlist_size__gt=0, capacity__gt=F("seats_taken") + F("seats_offered")
        )
        return sorted(
            set(entries.values_list("session_id", flat=True))
            | set(seat_free.values_list("pk", flat=True))
        )
