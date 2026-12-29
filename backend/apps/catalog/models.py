from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Session(models.Model):
    class Category(models.TextChoices):
        MEDITATION = "meditation", "Meditation"
        YOGA = "yoga", "Yoga"
        BREATHWORK = "breathwork", "Breathwork"
        SOUND = "sound", "Sound healing"
        AYURVEDA = "ayurveda", "Ayurveda"
        PHILOSOPHY = "philosophy", "Philosophy"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CANCELLED = "cancelled", "Cancelled"

    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sessions"
    )
    title = models.CharField(max_length=120)
    summary = models.CharField(max_length=200)
    description = models.TextField(max_length=5000)
    category = models.CharField(max_length=20, choices=Category.choices)
    cover_key = models.CharField(max_length=200, blank=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()  # derived from starts_at + duration by the service
    duration_minutes = models.PositiveSmallIntegerField(validators=[MinValueValidator(15)])
    capacity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    price_paise = models.PositiveIntegerField(default=0)  # integer paise, never floats
    meeting_url = models.URLField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at", "id"]
        indexes = [
            models.Index(fields=["status", "starts_at"]),
            models.Index(fields=["creator", "starts_at"]),
        ]

    def __str__(self):
        return self.title
