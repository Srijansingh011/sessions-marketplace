from datetime import timedelta

from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.journey.models import Reflection, Review
from apps.journey.tasks import send_follow_ups
from apps.notifications.models import Notification

from .base import ApiTestCase, client_for, make_session, make_user


def attended(user, days_ago=2, **session):
    session = make_session(starts_at=timezone.now() - timedelta(days=days_ago), **session)
    return Booking.objects.create(user=user, session=session, status="confirmed", amount_paise=0)


class JourneyCase(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user()
        self.client = client_for(self.user)
        self.booking = attended(self.user)
        self.creator = self.booking.session.creator

    def put(self, what, body, booking=None, client=None):
        return (client or self.client).put(
            f"/api/bookings/{(booking or self.booking).pk}/{what}", body
        )


class ReviewTests(JourneyCase):
    def test_review_can_be_written_changed_and_removed(self):
        body = self.put("review", {"rating": 4, "comment": "Lovely"}).json()
        self.assertEqual(body["review"], {"rating": 4, "comment": "Lovely"})
        self.put("review", {"rating": 5})
        self.assertEqual((Review.objects.get().rating, Review.objects.count()), (5, 1))
        gone = self.client.delete(f"/api/bookings/{self.booking.pk}/review").json()
        self.assertIsNone(gone["review"])

    def test_only_people_who_attended_can_review(self):
        self.assertEqual(
            self.put("review", {"rating": 1}, client=client_for(make_user())).status_code, 404
        )
        upcoming = Booking.objects.create(
            user=self.user, session=make_session(), status="confirmed", amount_paise=0
        )
        self.assertError(self.put("review", {"rating": 5}, upcoming), 409, "not_completed")
        Booking.objects.filter(pk=self.booking.pk).update(status="cancelled")
        self.assertError(self.put("review", {"rating": 1}), 409, "not_completed")
        for rating in (0, 6):
            self.assertEqual(self.put("review", {"rating": rating}).status_code, 400)

    def test_public_reviews_have_an_average_and_no_private_details(self):
        self.put("review", {"rating": 5, "comment": "Great"})
        self.put("reflection", {"text": "my secret"})
        other = attended(make_user())
        type(other.session).objects.filter(pk=other.session_id).update(creator=self.creator)
        Review.objects.create(booking=other, rating=4)
        response = client_for().get(f"/api/creators/{self.creator.pk}/reviews")
        self.assertEqual(response.json()["summary"], {"average": 4.5, "count": 2})
        self.assertNotIn(b"my secret", response.content)
        self.assertNotIn(self.user.email.encode(), response.content)


class ReflectionTests(JourneyCase):
    def test_reflection_is_only_ever_shown_to_its_writer(self):
        self.assertEqual(self.put("reflection", {"text": "my secret"}).json()["reflection"], "my secret")
        stranger = client_for(make_user())
        self.assertEqual(self.put("reflection", {"text": "x"}, client=stranger).status_code, 404)
        creator = client_for(self.creator)
        for url in (
            "/api/creator/bookings", "/api/creator/sessions", "/api/creator/overview",
            f"/api/sessions/{self.booking.session_id}", f"/api/creators/{self.creator.pk}/reviews",
        ):
            response = creator.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertNotIn(b"my secret", response.content, url)
        self.put("reflection", {"text": ""})
        self.assertFalse(Reflection.objects.exists())


class FavouriteTests(JourneyCase):
    def test_save_list_and_remove(self):
        url = f"/api/favourites/{self.creator.pk}"
        make_session(self.creator)
        for _ in range(2):
            self.assertEqual(self.client.put(url).status_code, 204)
        saved = self.client.get("/api/favourites").json()
        self.assertEqual([(f["id"], f["upcoming_sessions"]) for f in saved], [(self.creator.pk, 1)])
        self.assertNotIn("email", saved[0])
        self.assertEqual(client_for(make_user()).get("/api/favourites").json(), [])
        self.client.delete(url)
        self.assertEqual(self.client.get("/api/favourites").json(), [])

    def test_only_other_creators_can_be_saved(self):
        self.assertEqual(self.client.put(f"/api/favourites/{make_user().pk}").status_code, 404)
        me = client_for(self.creator).put(f"/api/favourites/{self.creator.pk}")
        self.assertError(me, 400, "own_profile")

    def test_favourites_shape_recommendations_and_the_catalog_filter(self):
        fan = make_user(interests=[])
        mine = make_session(self.creator, category="ayurveda")
        make_session(category="ayurveda")
        client = client_for(fan)
        client.put(f"/api/favourites/{self.creator.pk}")
        picks = client.get("/api/recommendations").json()
        self.assertEqual(
            [(p["session"]["id"], p["reason"]) for p in picks],
            [(mine.pk, "From a teacher you saved")],
        )
        found = client.get(f"/api/sessions?creator={self.creator.pk}").json()["results"]
        self.assertEqual([s["id"] for s in found], [mine.pk])


class JourneyTests(JourneyCase):
    def journey(self, start, end):
        return self.client.get(
            "/api/journey", {"start": start.isoformat(), "end": end.isoformat()}
        )

    def test_totals_cover_only_finished_sessions_in_the_period(self):
        now = timezone.now()
        attended(self.user, 3, category="yoga", duration_minutes=90)
        attended(self.user, 40)
        attended(make_user(), 1)
        for status in ("cancelled", "expired"):
            Booking.objects.filter(pk=attended(self.user, 1).pk).update(status=status)
        Booking.objects.create(
            user=self.user, session=make_session(), status="confirmed", amount_paise=0
        )
        body = self.journey(now - timedelta(days=30), now + timedelta(days=5)).json()
        self.assertEqual((body["sessions"], body["minutes"], body["teachers"]), (2, 150, 2))
        self.assertEqual(
            body["by_category"],
            [
                {"category": "yoga", "sessions": 1, "minutes": 90},
                {"category": "meditation", "sessions": 1, "minutes": 60},
            ],
        )
        self.assertEqual(len(body["activity"]), 2)
        self.assertEqual((body["all_time"]["sessions"], body["all_time"]["minutes"]), (3, 210))

    def test_bad_periods_and_signed_out_visitors_are_refused(self):
        now = timezone.now()
        self.assertEqual(self.journey(now, now - timedelta(days=1)).status_code, 400)
        self.assertEqual(self.journey(now - timedelta(days=900), now).status_code, 400)
        self.assertEqual(client_for().get("/api/journey").status_code, 401)

    def test_people_are_asked_once_after_a_session_ends(self):
        Booking.objects.all().delete()
        just_ended = make_session(starts_at=timezone.now() - timedelta(minutes=61))
        Booking.objects.create(
            user=self.user, session=just_ended, status="confirmed", amount_paise=0
        )
        attended(self.user, 5)  # too long ago
        Booking.objects.create(
            user=make_user(), session=just_ended, status="cancelled", amount_paise=0
        )
        send_follow_ups()
        send_follow_ups()
        note = Notification.objects.get()
        self.assertEqual((note.user, note.kind), (self.user, "session_finished"))
