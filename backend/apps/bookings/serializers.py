from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer
from apps.catalog.models import Session
from apps.core.storage import media_url

from .models import Booking


class BookedSessionSerializer(serializers.ModelSerializer):
    creator = PublicUserSerializer()
    cover_url = serializers.SerializerMethodField()

    class Meta:
        model = Session
        fields = [
            "id",
            "title",
            "category",
            "cover_url",
            "starts_at",
            "ends_at",
            "duration_minutes",
            "status",
            "creator",
        ]

    def get_cover_url(self, session) -> str:
        return media_url(session.cover_key)


class BookingSerializer(serializers.ModelSerializer):
    """For the person who booked. It holds their private reflection, so never show it to others."""

    session = BookedSessionSerializer()
    meeting_url = serializers.SerializerMethodField()
    refund_status = serializers.SerializerMethodField()
    completed = serializers.BooleanField(source="is_completed")
    review = serializers.SerializerMethodField()
    reflection = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id",
            "status",
            "amount_paise",
            "hold_expires_at",
            "created_at",
            "session",
            "meeting_url",
            "refund_status",
            "completed",
            "review",
            "reflection",
        ]

    def get_review(self, booking) -> dict | None:
        review = getattr(booking, "review", None)
        return review and {"rating": review.rating, "comment": review.comment}

    def get_reflection(self, booking) -> str:
        reflection = getattr(booking, "reflection", None)
        return reflection.text if reflection else ""

    def get_meeting_url(self, booking) -> str:
        confirmed = booking.status == Booking.Status.CONFIRMED
        return booking.session.meeting_url if confirmed else ""

    def get_refund_status(self, booking) -> str | None:
        statuses = {payment.status for payment in booking.payments.all()}
        return next((s for s in ("refund_pending", "refunded") if s in statuses), None)


class CreatorBookingSerializer(serializers.ModelSerializer):
    guest = PublicUserSerializer(source="user")
    session = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = ["id", "status", "amount_paise", "created_at", "guest", "session"]

    def get_session(self, booking) -> dict:
        session = booking.session
        return {"id": session.pk, "title": session.title, "starts_at": session.starts_at}


class BookingCreateSerializer(serializers.Serializer):
    session_id = serializers.IntegerField(min_value=1)


class BookingQuerySerializer(serializers.Serializer):
    scope = serializers.ChoiceField(choices=["active", "past"], default="active")


class CreatorBookingQuerySerializer(serializers.Serializer):
    session = serializers.IntegerField(min_value=1, required=False)
