from datetime import timedelta

from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import PublicUserSerializer
from apps.bookings.serializers import BookingSerializer

from .models import Review


class ReviewWriteSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1000, allow_blank=True, default="")


class ReflectionWriteSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=5000, allow_blank=True)


class PublicReviewSerializer(serializers.ModelSerializer):
    """What everyone sees. Never add the reflection here."""

    author = PublicUserSerializer(source="booking.user")
    session_title = serializers.CharField(source="booking.session.title")

    class Meta:
        model = Review
        fields = ["id", "rating", "comment", "created_at", "author", "session_title"]


class FavouriteSerializer(PublicUserSerializer):
    upcoming_sessions = serializers.IntegerField()

    class Meta(PublicUserSerializer.Meta):
        model = User
        fields = [*PublicUserSerializer.Meta.fields, "upcoming_sessions"]


class PeriodSerializer(serializers.Serializer):
    """The browser sends the month's edges, because only it knows the person's time zone."""

    start = serializers.DateTimeField()
    end = serializers.DateTimeField()

    def validate(self, data):
        if not timedelta(0) < data["end"] - data["start"] <= timedelta(days=366):
            raise serializers.ValidationError("Choose a period of up to one year.")
        return data


class TotalsSerializer(serializers.Serializer):
    sessions = serializers.IntegerField()
    minutes = serializers.IntegerField()
    teachers = serializers.IntegerField()


class CategorySerializer(serializers.Serializer):
    category = serializers.CharField()
    sessions = serializers.IntegerField()
    minutes = serializers.IntegerField()


class JourneySerializer(TotalsSerializer):
    by_category = CategorySerializer(many=True)
    activity = BookingSerializer(many=True)
    all_time = TotalsSerializer()
