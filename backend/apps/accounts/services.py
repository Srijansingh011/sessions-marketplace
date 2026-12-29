import base64
import hashlib
import json
import secrets
from dataclasses import dataclass

from django.conf import settings
from django.db import transaction
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.exceptions import DomainError, NotFound, Unauthorized
from apps.core.images import ImageService
from apps.core.redis import get_redis

from .models import User
from .oauth import PROVIDERS, get_provider
from .repositories import UserRepository

STATE_TTL_SECONDS = 600
DEMO_EMAILS = {"user": "seeker@demo.example", "creator": "creator@demo.example"}


@dataclass(frozen=True)
class TokenPair:
    access: str
    refresh: str


class TokenService:
    def __init__(self, users=None):
        self.users = users or UserRepository()

    def issue(self, user):
        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role  # A hint for clients. The API checks the database role.
        return TokenPair(str(refresh.access_token), str(refresh))

    def rotate(self, raw_refresh):
        """Swap a refresh token for a new pair; the old one can't be used again."""
        try:
            old = RefreshToken(raw_refresh or "")
            user = self.users.by_id(old["user_id"])
            if user is None:
                raise Unauthorized("Please sign in again.")
            old.blacklist()
        except TokenError as exc:
            raise Unauthorized("Please sign in again.") from exc
        return user, self.issue(user)

    def revoke(self, raw_refresh):
        try:
            RefreshToken(raw_refresh or "").blacklist()
        except TokenError:
            pass  # Already expired or revoked: the user is signed out either way.


class AuthService:
    def __init__(self, users=None, tokens=None):
        self.users = users or UserRepository()
        self.tokens = tokens or TokenService(self.users)

    def options(self):
        return {
            "providers": [name for name, provider in PROVIDERS.items() if provider.configured],
            "demo": settings.ENABLE_DEMO_LOGIN,
        }

    def start(self, provider_name):
        provider = get_provider(provider_name)
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        digest = hashlib.sha256(verifier.encode()).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
        get_redis().set(
            f"oauth:{state}",
            json.dumps({"provider": provider_name, "verifier": verifier}),
            ex=STATE_TTL_SECONDS,
        )
        return provider.build_authorize_url(state, challenge), state

    def complete(self, provider_name, code, state, browser_state):
        provider = get_provider(provider_name)
        # The state must match this browser's cookie, and works only once.
        if not browser_state or not secrets.compare_digest(state.encode(), browser_state.encode()):
            raise DomainError("Sign-in could not be verified. Please try again.", "oauth_state")
        saved = json.loads(get_redis().getdel(f"oauth:{state}") or "{}")
        if saved.get("provider") != provider_name:
            raise DomainError("That sign-in link has expired. Please try again.", "oauth_state")
        profile = provider.fetch_profile(code, saved["verifier"])
        user = self._find_or_create(provider_name, profile)
        if not user.is_active:
            raise Unauthorized("This account is disabled.")
        return user, self.tokens.issue(user)

    @transaction.atomic
    def _find_or_create(self, provider_name, profile):
        user = self.users.by_identity(provider_name, profile.subject)
        if user is None:
            # Providers only return verified emails, so linking by email is safe.
            user = self.users.by_email(profile.email) or self.users.create(
                email=profile.email, name=profile.name[:120]
            )
            self.users.add_identity(user, provider_name, profile.subject)
        if profile.avatar_url and user.provider_avatar_url != profile.avatar_url:
            self.users.update(user, provider_avatar_url=profile.avatar_url[:500])
        return user

    def demo_login(self, role):
        """Lets reviewers try both roles without OAuth keys. Off unless enabled."""
        if not settings.ENABLE_DEMO_LOGIN:
            raise NotFound("Demo sign-in is disabled.")
        user = self.users.by_email(DEMO_EMAILS[role])
        if user is None:
            raise NotFound("Demo accounts are missing. Set SEED_DEMO_DATA=true and restart.")
        return user, self.tokens.issue(user)


class ProfileService:
    def __init__(self, users=None, images=None):
        self.users = users or UserRepository()
        self._images = images

    @property
    def images(self):
        return self._images or ImageService()

    def update(self, user, **fields):
        return self.users.update(user, **fields) if fields else user

    def set_avatar(self, user, upload):
        key = self.images.replace(user.avatar_key, upload, "avatars", 512)
        return self.users.update(user, avatar_key=key)

    def become_creator(self, user):
        return self.users.update(user, role=User.Role.CREATOR)
