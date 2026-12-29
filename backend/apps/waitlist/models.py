from django.conf import settings
from django.db import models
from django.db.models import Q


class WaitlistEntry(models.Model):
    """One person's place in the line for a full session. The id gives the order."""

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        OFFERED = "offered", "Seat offered"
        CLAIMED = "claimed", "Claimed"
        MISSED = "missed", "Offer ran out"
        LEFT = "left", "Left"
        CLOSED = "closed", "Session closed"

    LIVE = (Status.WAITING, Status.OFFERED)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="waitlist_entries"
    )
    session = models.ForeignKey(
        "catalog.Session", on_delete=models.CASCADE, related_name="waitlist_entries"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING)
    offer_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["session", "status", "id"])]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "session"],
                condition=Q(status__in=["waiting", "offered"]),
                name="one_live_waitlist_entry_per_session",
            )
        ]
