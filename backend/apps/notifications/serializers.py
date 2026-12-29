from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "body", "session_id", "read_at", "created_at"]


class MarkReadSerializer(serializers.Serializer):
    up_to = serializers.IntegerField(min_value=1)
