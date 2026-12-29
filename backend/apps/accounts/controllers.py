from django.conf import settings
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    DemoLoginSerializer,
    MeSerializer,
    OAuthCallbackSerializer,
    ProfileUpdateSerializer,
)
from .services import STATE_TTL_SECONDS, AuthService, ProfileService, TokenService


class AuthController(APIView):
    """Base for sign-in endpoints: public, strictly limited, cookie-aware."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    @staticmethod
    def set_cookie(response, name, value, max_age):
        response.set_cookie(
            name,
            value,
            max_age=max_age,
            path=settings.AUTH_COOKIE_PATH,
            httponly=True,
            secure=settings.HTTPS,
            samesite="Lax",
        )

    @staticmethod
    def drop_cookie(response, name):
        response.delete_cookie(name, path=settings.AUTH_COOKIE_PATH, samesite="Lax")

    def signed_in(self, user, tokens):
        """Access token goes in the body; refresh token only in an HttpOnly cookie."""
        response = Response({"access": tokens.access, "user": MeSerializer(user).data})
        lifetime = settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
        self.set_cookie(
            response, settings.REFRESH_COOKIE, tokens.refresh, int(lifetime.total_seconds())
        )
        return response


class AuthOptionsController(AuthController):
    throttle_scope = "default"

    def get(self, request):
        return Response(AuthService().options())


class OAuthStartController(AuthController):
    def post(self, request, provider):
        url, state = AuthService().start(provider)
        response = Response({"authorize_url": url})
        self.set_cookie(response, settings.OAUTH_STATE_COOKIE, state, STATE_TTL_SECONDS)
        return response


class OAuthCallbackController(AuthController):
    def post(self, request, provider):
        data = OAuthCallbackSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user, tokens = AuthService().complete(
            provider,
            browser_state=request.COOKIES.get(settings.OAUTH_STATE_COOKIE),
            **data.validated_data,
        )
        response = self.signed_in(user, tokens)
        self.drop_cookie(response, settings.OAUTH_STATE_COOKIE)
        return response


class DemoLoginController(AuthController):
    def post(self, request):
        data = DemoLoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return self.signed_in(*AuthService().demo_login(data.validated_data["role"]))


class RefreshController(AuthController):
    throttle_scope = "default"  # Runs on every page load, so it needs a roomier bucket.

    def post(self, request):
        return self.signed_in(*TokenService().rotate(request.COOKIES.get(settings.REFRESH_COOKIE)))


class LogoutController(AuthController):
    throttle_scope = "default"

    def post(self, request):
        TokenService().revoke(request.COOKIES.get(settings.REFRESH_COOKIE))
        response = Response(status=204)
        self.drop_cookie(response, settings.REFRESH_COOKIE)
        return response


class MeController(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)

    def patch(self, request):
        data = ProfileUpdateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = ProfileService().update(request.user, **data.validated_data)
        return Response(MeSerializer(user).data)


class AvatarController(APIView):
    parser_classes = [MultiPartParser]
    throttle_scope = "upload"

    def post(self, request):
        user = ProfileService().set_avatar(request.user, request.FILES.get("image"))
        return Response(MeSerializer(user).data)


class BecomeCreatorController(APIView):
    def post(self, request):
        return Response(MeSerializer(ProfileService().become_creator(request.user)).data)
