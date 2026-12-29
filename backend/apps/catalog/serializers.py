from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer
from apps.core.storage import media_url

from .models import Session
from .repositories import SORTS


class SessionSerializer(serializers.ModelSerializer):
    """Public view. meeting_url is left out: only people with a seat may see it."""

    creator = PublicUserSerializer()
    cover_url = serializers.SerializerMethodField()
    seats_left = serializers.SerializerMethodField()

    class Meta:
        model = Session
        fields = [
            "id",
            "title",
            "summary",
            "description",
            "category",
            "cover_url",
            "starts_at",
            "ends_at",
            "duration_minutes",
            "capacity",
            "seats_left",
            "price_paise",
            "status",
            "creator",
        ]

    def get_cover_url(self, session) -> str:
        return media_url(session.cover_key)

    def get_seats_left(self, session) -> int:
        """Seats anyone can book now. Freed seats go to the waitlist first."""
        kept = session.seats_taken + session.seats_offered + session.waitlist_size
        return max(0, session.capacity - kept)


class CreatorSessionSerializer(SessionSerializer):
    seats_taken = serializers.IntegerField()
    waitlist_size = serializers.IntegerField()

    class Meta(SessionSerializer.Meta):
        fields = [*SessionSerializer.Meta.fields, "meeting_url", "seats_taken", "waitlist_size"]


class SessionWriteSerializer(serializers.Serializer):
    title = serializers.CharField(min_length=4, max_length=120)
    summary = serializers.CharField(min_length=10, max_length=200)
    description = serializers.CharField(min_length=20, max_length=5000)
    category = serializers.ChoiceField(choices=Session.Category.choices)
    starts_at = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField(min_value=15, max_value=480)
    capacity = serializers.IntegerField(min_value=1, max_value=1000)
    price_paise = serializers.IntegerField(min_value=0, max_value=10_000_000)
    meeting_url = serializers.URLField(max_length=500, allow_blank=True, required=False)
    # "cancelled" is missing on purpose: cancelling has its own endpoint, with refunds.
    status = serializers.ChoiceField(
        choices=[Session.Status.DRAFT, Session.Status.PUBLISHED], required=False
    )

    def validate_price_paise(self, value):
        if 0 < value < 100:
            raise serializers.ValidationError("The lowest paid price is ₹1.")
        return value


class CatalogQuerySerializer(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, max_length=100)
    category = serializers.ChoiceField(
        choices=Session.Category.choices, required=False, allow_blank=True
    )
    price = serializers.ChoiceField(choices=["free", "paid"], required=False, allow_blank=True)
    sort = serializers.ChoiceField(choices=list(SORTS), required=False)
    creator = serializers.IntegerField(min_value=1, required=False)
    prahar = serializers.IntegerField(min_value=1, max_value=8, required=False)
    tz = serializers.CharField(max_length=64, default="Asia/Kolkata")

    def validate_tz(self, name):
        try:
            return ZoneInfo(name)
        except (ValueError, OSError, ZoneInfoNotFoundError):
            raise serializers.ValidationError("Unknown time zone.") from None
