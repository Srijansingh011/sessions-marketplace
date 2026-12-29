"""OAuth 2.0 authorization-code clients (with PKCE) for Google and GitHub."""

from dataclasses import dataclass
from urllib.parse import urlencode

import requests
from django.conf import settings

from apps.core.exceptions import DomainError, NotFound, ServiceUnavailable

TIMEOUT = 10


@dataclass(frozen=True)
class OAuthProfile:
    subject: str
    email: str  # always verified by the provider
    name: str
    avatar_url: str


class OAuthProvider:
    name = ""
    authorize_url = ""
    token_url = ""
    scope = ""

    @property
    def credentials(self):
        return settings.OAUTH[self.name]

    @property
    def configured(self):
        return bool(self.credentials["client_id"] and self.credentials["client_secret"])

    @property
    def redirect_uri(self):
        return f"{settings.PUBLIC_URL}/auth/callback/{self.name}"

    def build_authorize_url(self, state, code_challenge):
        params = {
            "client_id": self.credentials["client_id"],
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": self.scope,
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        return f"{self.authorize_url}?{urlencode(params)}"

    def fetch_profile(self, code, code_verifier):
        token = self._exchange(code, code_verifier)
        return self._load_profile(token)

    def _exchange(self, code, code_verifier):
        payload = self._request(
            "POST",
            self.token_url,
            headers={"Accept": "application/json"},
            data={
                "client_id": self.credentials["client_id"],
                "client_secret": self.credentials["client_secret"],
                "code": code,
                "code_verifier": code_verifier,
                "redirect_uri": self.redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        # GitHub reports a bad code as 200 with an "error" body.
        if "access_token" not in payload:
            raise DomainError("That sign-in link has expired. Please try again.", "oauth_failed")
        return payload["access_token"]

    def _get(self, url, token):
        return self._request(
            "GET", url, headers={"Accept": "application/json", "Authorization": f"Bearer {token}"}
        )

    def _request(self, method, url, **kwargs):
        try:
            response = requests.request(method, url, timeout=TIMEOUT, **kwargs)
        except requests.RequestException as exc:
            raise ServiceUnavailable(f"Could not reach {self.name.title()}. Try again.") from exc
        if response.status_code >= 500:
            raise ServiceUnavailable(f"{self.name.title()} is not responding. Try again.")
        if not response.ok:
            raise DomainError("Sign-in was rejected. Please try again.", "oauth_failed")
        return response.json()

    def _load_profile(self, token):
        raise NotImplementedError


class GoogleProvider(OAuthProvider):
    name = "google"
    authorize_url = "https://accounts.google.com/o/oauth2/v2/auth"
    token_url = "https://oauth2.googleapis.com/token"
    scope = "openid email profile"

    def _load_profile(self, token):
        data = self._get("https://openidconnect.googleapis.com/v1/userinfo", token)
        if not data.get("email") or not data.get("email_verified"):
            raise DomainError("Verify your Google email first.", "email_unverified")
        return OAuthProfile(
            subject=data["sub"],
            email=data["email"],
            name=data.get("name") or data["email"].split("@")[0],
            avatar_url=data.get("picture", ""),
        )


class GitHubProvider(OAuthProvider):
    name = "github"
    authorize_url = "https://github.com/login/oauth/authorize"
    token_url = "https://github.com/login/oauth/access_token"
    scope = "read:user user:email"

    def _load_profile(self, token):
        data = self._get("https://api.github.com/user", token)
        emails = self._get("https://api.github.com/user/emails", token)
        email = next((e["email"] for e in emails if e["primary"] and e["verified"]), None)
        if not email:
            raise DomainError("Verify your primary GitHub email first.", "email_unverified")
        return OAuthProfile(
            subject=str(data["id"]),
            email=email,
            name=data.get("name") or data["login"],
            avatar_url=data.get("avatar_url", ""),
        )


PROVIDERS = {provider.name: provider for provider in (GoogleProvider(), GitHubProvider())}


def get_provider(name):
    provider = PROVIDERS.get(name)
    if provider is None:
        raise NotFound("Unknown sign-in provider.")
    if not provider.configured:
        raise ServiceUnavailable(f"{name.title()} sign-in is not configured.", "oauth_unconfigured")
    return provider
