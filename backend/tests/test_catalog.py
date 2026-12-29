import io
from datetime import timedelta
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.catalog.models import Session

from .base import ApiTestCase, client_for, make_session, make_user


class CatalogTests(ApiTestCase):
    def test_lists_only_upcoming_published_sessions(self):
        shown = make_session()
        make_session(status="draft")
        make_session(status="cancelled")
        make_session(starts_at=timezone.now() - timedelta(hours=1))
        results = client_for().get("/api/sessions").json()["results"]
        self.assertEqual([r["id"] for r in results], [shown.pk])

    def test_filters(self):
        make_session(title="Free flow", category="yoga")
        make_session(title="Paid flow", category="yoga", price_paise=5000)
        client = client_for()
        titles = lambda q: [r["title"] for r in client.get(f"/api/sessions?{q}").json()["results"]]
        self.assertEqual(titles("category=yoga&price=paid"), ["Paid flow"])
        self.assertEqual(titles("q=free"), ["Free flow"])
        self.assertEqual(titles("sort=price_high"), ["Paid flow", "Free flow"])
        self.assertEqual(client.get("/api/sessions?sort=evil").status_code, 400)

    def test_public_detail_hides_private_fields_and_drafts(self):
        body = client_for().get(f"/api/sessions/{make_session().pk}").json()
        self.assertNotIn("meeting_url", body)
        self.assertNotIn("email", body["creator"])
        draft = make_session(status="draft")
        self.assertEqual(client_for().get(f"/api/sessions/{draft.pk}").status_code, 404)


class CreatorSessionTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.creator = make_user(User.Role.CREATOR)
        self.client = client_for(self.creator)

    def payload(self, **extra):
        return {
            "title": "Evening chant",
            "summary": "Chanting together",
            "description": "An hour of simple call and response.",
            "category": "sound",
            "starts_at": (timezone.now() + timedelta(days=2)).isoformat(),
            "duration_minutes": 45,
            "capacity": 10,
            "price_paise": 20000,
            **extra,
        }

    def test_crud(self):
        created = self.client.post("/api/creator/sessions", self.payload())
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.json()["status"], "draft")
        url = f"/api/creator/sessions/{created.json()['id']}"
        self.assertEqual(self.client.patch(url, {"status": "published"}).json()["status"], "published")
        moved = self.client.patch(url, {"duration_minutes": 90}).json()
        self.assertEqual(moved["duration_minutes"], 90)
        session = Session.objects.get()
        self.assertEqual(session.ends_at - session.starts_at, timedelta(minutes=90))
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_rejects_bad_input(self):
        past = (timezone.now() - timedelta(days=1)).isoformat()
        self.assertError(
            self.client.post("/api/creator/sessions", self.payload(starts_at=past)),
            400, "starts_in_past",
        )
        response = self.client.post("/api/creator/sessions", self.payload(capacity=0))
        self.assertIn("capacity", response.json()["error"]["fields"])

    def test_cannot_touch_someone_elses_session(self):
        url = f"/api/creator/sessions/{make_session().pk}"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"title": "Hijacked"}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertEqual(self.client.post(f"{url}/cancel").status_code, 404)

    def test_booked_session_is_protected(self):
        session = make_session(self.creator)
        for _ in range(2):
            Booking.objects.create(
                user=make_user(), session=session, status="confirmed", amount_paise=0
            )
        url = f"/api/creator/sessions/{session.pk}"
        self.assertError(self.client.delete(url), 409, "has_bookings")
        self.assertError(self.client.patch(url, {"capacity": 1}), 409, "capacity_too_low")

    def test_cover_upload_accepts_only_real_images(self):
        url = f"/api/creator/sessions/{make_session(self.creator).pk}/cover"
        buffer = io.BytesIO()
        Image.new("RGB", (40, 20), "teal").save(buffer, "PNG")
        good = SimpleUploadedFile("a.png", buffer.getvalue(), "image/png")
        fake = SimpleUploadedFile("a.png", b"<svg onload=alert(1)>", "image/png")
        with patch("apps.core.storage.ObjectStorage.put") as put:
            response = self.client.post(url, {"image": good}, format="multipart")
            self.assertRegex(response.json()["cover_url"], r"^/media/covers/\w+\.webp$")
            self.assertEqual(put.call_args.args[1][8:12], b"WEBP")
            rejected = self.client.post(url, {"image": fake}, format="multipart")
            self.assertError(rejected, 400, "image_invalid")
