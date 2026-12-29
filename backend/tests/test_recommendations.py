from datetime import timedelta

from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import Booking

from .base import ApiTestCase, client_for, make_session, make_user


class InterestTests(ApiTestCase):
    def test_new_user_has_not_been_asked(self):
        self.assertIsNone(client_for(make_user()).get("/api/me").json()["interests"])

    def test_saves_interests_without_repeats_and_allows_skipping(self):
        client = client_for(make_user())
        save = lambda value: client.patch("/api/me", {"interests": value}, format="json")
        self.assertEqual(save(["sleep", "yoga", "sleep"]).json()["interests"], ["sleep", "yoga"])
        self.assertEqual(save([]).json()["interests"], [])
        self.assertEqual(save(["gambling"]).status_code, 400)

    def test_interests_are_private(self):
        creator = make_user(User.Role.CREATOR, interests=["stress"])
        body = client_for().get(f"/api/sessions/{make_session(creator).pk}").json()
        self.assertNotIn("interests", body["creator"])


class RecommendationTests(ApiTestCase):
    def picks(self, user):
        response = client_for(user).get("/api/recommendations")
        self.assertEqual(response.status_code, 200, response.content)
        return [(p["session"]["id"], p["reason"]) for p in response.json()]

    def test_needs_sign_in(self):
        self.assertEqual(client_for().get("/api/recommendations").status_code, 401)

    def test_nothing_to_go_on_gives_nothing(self):
        make_session()
        self.assertEqual(self.picks(make_user()), [])
        self.assertEqual(self.picks(make_user(interests=[])), [])

    def test_matches_category_and_wording_with_a_reason(self):
        make_session(title="Reading group", category="philosophy")
        nidra = make_session(title="Yoga Nidra for Deep Rest", category="yoga")
        self.assertEqual(
            self.picks(make_user(interests=["sleep"])),
            [(nidra.pk, "Matches your goal: better sleep")],
        )

    def test_more_matching_interests_rank_higher(self):
        soon = make_session(title="Morning flow", category="yoga")
        later = make_session(
            title="Yoga Nidra for sleep", category="yoga",
            starts_at=timezone.now() + timedelta(days=5),
        )
        picks = self.picks(make_user(interests=["yoga", "sleep"]))
        self.assertEqual([p[0] for p in picks], [later.pk, soon.pk])

    def test_words_match_from_their_start(self):
        make_session(title="Forest interests", summary="A bunch of remindful things", category="ayurveda")
        self.assertEqual(self.picks(make_user(interests=["meditation", "sleep"])), [])

    def test_leaves_out_what_cannot_be_booked(self):
        user = make_user(User.Role.CREATOR, interests=["meditation"])
        make_session(user)
        make_session(status="draft")
        make_session(starts_at=timezone.now() - timedelta(hours=1))
        full = make_session(capacity=1)
        Booking.objects.create(user=make_user(), session=full, status="confirmed", amount_paise=0)
        booked = make_session()
        Booking.objects.create(user=user, session=booked, status="confirmed", amount_paise=0)
        available = make_session()
        self.assertEqual([p[0] for p in self.picks(user)], [available.pk])

    def test_learns_from_past_bookings(self):
        user = make_user(interests=[])
        past = make_session(category="sound", starts_at=timezone.now() - timedelta(days=2))
        Booking.objects.create(user=user, session=past, status="confirmed", amount_paise=0)
        upcoming = make_session(category="sound")
        make_session(category="yoga")
        self.assertEqual(
            self.picks(user), [(upcoming.pk, "Because you booked sound healing before")]
        )

    def test_shows_at_most_three(self):
        for _ in range(5):
            make_session()
        self.assertEqual(len(self.picks(make_user(interests=["meditation"]))), 3)
