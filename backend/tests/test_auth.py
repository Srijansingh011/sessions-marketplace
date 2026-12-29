from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.test import override_settings

from apps.accounts.models import OAuthIdentity, User
from apps.accounts.oauth import GitHubProvider, GoogleProvider, OAuthProfile
from apps.core.exceptions import DomainError

from .base import ApiTestCase, api_operations, client_for, make_session, make_user

KEYS = {name: {"client_id": "id", "client_secret": "secret"} for name in ("google", "github")}


@override_settings(OAUTH=KEYS)
class OAuthTests(ApiTestCase):
    def sign_in(self, client, provider=GoogleProvider, email="a@example.com", subject="1"):
        start = client.post(f"/api/auth/{provider.name}/start")
        query = parse_qs(urlparse(start.json()["authorize_url"]).query)
        self.assertEqual(query["code_challenge_method"], ["S256"])
        profile = OAuthProfile(subject, email, "Asha", "https://img.example/a.png")
        with patch.object(provider, "fetch_profile", return_value=profile):
            return client.post(
                f"/api/auth/{provider.name}/callback", {"code": "c", "state": query["state"][0]}
            )

    def test_sign_in_issues_a_working_jwt_and_httponly_refresh_cookie(self):
        client = client_for()
        response = self.sign_in(client)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("refresh", response.json())
        cookie = response.cookies["refresh_token"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
        self.assertEqual(client.get("/api/me").json()["email"], "a@example.com")
        self.assertEqual(client.get("/api/me").json()["role"], "user")

    def test_google_and_github_link_to_one_account(self):
        self.sign_in(client_for(), GoogleProvider, subject="g1")
        self.sign_in(client_for(), GitHubProvider, subject="h1")
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(OAuthIdentity.objects.count(), 2)

    def test_state_from_another_browser_is_rejected(self):
        start = client_for().post("/api/auth/google/start").json()
        state = parse_qs(urlparse(start["authorize_url"]).query)["state"][0]
        response = client_for().post("/api/auth/google/callback", {"code": "c", "state": state})
        self.assertError(response, 400, "oauth_state")

    def test_state_works_only_once(self):
        client = client_for()
        start = client.post("/api/auth/google/start").json()
        state = parse_qs(urlparse(start["authorize_url"]).query)["state"][0]
        body = {"code": "c", "state": state}
        with patch.object(GoogleProvider, "fetch_profile", side_effect=DomainError("no", "x")):
            client.post("/api/auth/google/callback", body)
            self.assertError(client.post("/api/auth/google/callback", body), 400, "oauth_state")

    def test_unverified_google_email_is_rejected(self):
        data = {"sub": "1", "email": "victim@example.com", "email_verified": False}
        with patch.object(GoogleProvider, "_get", return_value=data):
            with self.assertRaises(DomainError):
                GoogleProvider()._load_profile("token")

    def test_refresh_rotates_and_old_token_is_dead(self):
        client = client_for()
        old = self.sign_in(client).cookies["refresh_token"].value
        self.assertEqual(client.post("/api/auth/refresh").status_code, 200)
        client.cookies["refresh_token"] = old
        self.assertError(client.post("/api/auth/refresh"), 401, "unauthorized")

    def test_logout_revokes_refresh(self):
        client = client_for()
        token = self.sign_in(client).cookies["refresh_token"].value
        client.post("/api/auth/logout")
        client.cookies["refresh_token"] = token
        self.assertEqual(client.post("/api/auth/refresh").status_code, 401)


class RoleTests(ApiTestCase):
    def test_users_cannot_reach_creator_endpoints(self):
        client = client_for(make_user())
        for path in ("sessions", "bookings", "overview"):
            self.assertEqual(client.get(f"/api/creator/{path}").status_code, 403, path)
        self.assertEqual(client.post("/api/creator/sessions", {}).status_code, 403)

    def test_every_creator_endpoint_refuses_everyone_else(self):
        """Walks the whole URL map, so a new endpoint without the role check fails here."""
        session = make_session()
        checked = 0
        for route, method in api_operations():
            if not route.startswith("/api/creator/"):
                continue
            url = route.replace("{session_id}", str(session.pk))
            for user, expected in ((None, 401), (make_user(), 403)):
                response = getattr(client_for(user), method.lower())(url)
                self.assertEqual(response.status_code, expected, f"{method} {route}")
            checked += 1
        self.assertGreaterEqual(checked, 9)
        session.refresh_from_db()
        self.assertEqual(session.status, "published")

    def test_role_cannot_be_set_through_the_profile(self):
        user = make_user()
        client_for(user).patch("/api/me", {"name": "New name", "role": "creator"})
        user.refresh_from_db()
        self.assertEqual((user.name, user.role), ("New name", "user"))

    def test_become_creator_unlocks_creator_endpoints(self):
        client = client_for(make_user())
        self.assertEqual(client.post("/api/me/become-creator").json()["role"], "creator")
        self.assertEqual(client.get("/api/creator/overview").status_code, 200)

    def test_anonymous_can_browse_but_not_book(self):
        session = make_session()
        client = client_for()
        self.assertEqual(client.get("/api/sessions").json()["count"], 1)
        self.assertEqual(client.post("/api/bookings", {"session_id": session.pk}).status_code, 401)

    @override_settings(ENABLE_DEMO_LOGIN=False)
    def test_demo_login_can_be_disabled(self):
        self.assertEqual(client_for().post("/api/auth/demo", {"role": "user"}).status_code, 404)


class RateLimitTests(ApiTestCase):
    @override_settings(RATE_LIMITS={"default": (3, 1), "auth": (2, 1)})
    def test_bucket_empties_then_answers_429_with_retry_after(self):
        client = client_for(make_user())
        codes = [client.get("/api/me").status_code for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])
        self.assertGreater(int(client.get("/api/me")["Retry-After"]), 0)
        # Buckets are per user, so someone else is unaffected.
        self.assertEqual(client_for(make_user()).get("/api/me").status_code, 200)

    @override_settings(RATE_LIMITS={"default": (1, 1200)})
    def test_bucket_refills(self):
        import time

        client = client_for(make_user())
        client.get("/api/me")
        time.sleep(0.1)
        self.assertEqual(client.get("/api/me").status_code, 200)
