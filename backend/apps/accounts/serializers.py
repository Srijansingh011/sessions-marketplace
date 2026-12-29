from rest_framework import serializers

from apps.core.storage import media_url

from .models import User


def avatar_url(user):
    return media_url(user.avatar_key) or user.provider_avatar_url


class PublicUserSerializer(serializers.ModelSerializer):
    """What anyone may see about a user. Never add the email here."""

    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name", "bio", "avatar_url"]

    def get_avatar_url(self, user) -> str:
        return avatar_url(user)


class MeSerializer(PublicUserSerializer):
    class Meta(PublicUserSerializer.Meta):
        fields = [*PublicUserSerializer.Meta.fields, "email", "role", "interests", "created_at"]


class ProfileUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=120, required=False)
    bio = serializers.CharField(max_length=500, allow_blank=True, required=False)
    interests = serializers.ListField(
        child=serializers.ChoiceField(choices=User.Interest.choices),
        max_length=len(User.Interest),
        required=False,
    )

    def validate_interests(self, value):
        return list(dict.fromkeys(value))  # drop repeats, keep the order


class OAuthCallbackSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=2048)
    state = serializers.CharField(max_length=256)


class DemoLoginSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User.Role.choices)
