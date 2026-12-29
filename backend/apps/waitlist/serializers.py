from rest_framework import serializers

from apps.bookings.serializers import BookedSessionSerializer

from .models import WaitlistEntry


class WaitlistEntrySerializer(serializers.ModelSerializer):
    session = BookedSessionSerializer()
    position = serializers.IntegerField()
    price_paise = serializers.IntegerField(source="session.price_paise")

    class Meta:
        model = WaitlistEntry
        fields = ["id", "status", "position", "offer_expires_at", "price_paise", "session"]
