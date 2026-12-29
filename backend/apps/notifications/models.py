from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        SEAT_OFFERED = "seat_offered", "Seat offered"
        OFFER_MISSED = "offer_missed", "Offer ran out"
        SESSION_FINISHED = "session_finished", "Session finished"
        SESSION_CANCELLED = "session_cancelled", "Session cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=200)
    body = models.CharField(max_length=300)
    session = models.ForeignKey("catalog.Session", on_delete=models.SET_NULL, null=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["user", "-id"])]
