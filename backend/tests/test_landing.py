from datetime import UTC, datetime, timedelta

from django.utils import timezone

from apps.bookings.models import Booking

from .base import ApiTestCase, client_for, make_session, make_user


def at(hour, minute=0):
    day = timezone.now() + timedelta(days=5)
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=UTC)


class PraharFilterTests(ApiTestCase):
    def ids(self, **params):
        response = client_for().get("/api/sessions", params)
        self.assertEqual(response.status_code, 200)
        return {s["id"] for s in response.json()["results"]}

    def test_hours_are_the_visitors_own(self):
        six_am = make_session(starts_at=at(0, 30))  # 6:00 in India
        before_nine = make_session(starts_at=at(3, 29))  # 8:59
        nine = make_session(starts_at=at(3, 30))  # 9:00
        after_midnight = make_session(starts_at=at(19))  # 0:30
        for tz in ("Asia/Kolkata", "Asia/Calcutta"):  # browsers still send the old name
            self.assertEqual(self.ids(prahar=1, tz=tz), {six_am.pk, before_nine.pk})
        self.assertEqual(self.ids(prahar=2), {nine.pk})
        self.assertEqual(self.ids(prahar=7), {after_midnight.pk})
        self.assertEqual(self.ids(prahar=7, tz="UTC"), {six_am.pk})

    def test_bad_values_are_refused(self):
        for params in ({"prahar": 9}, {"prahar": 1, "tz": "Mars/Base"}, {"tz": "../etc/passwd"}):
            self.assertEqual(client_for().get("/api/sessions", params).status_code, 400, params)


class BookingPageTests(ApiTestCase):
    def test_only_the_owner_can_open_a_booking(self):
        user = make_user()
        booking = Booking.objects.create(
            user=user, session=make_session(), status="confirmed", amount_paise=0
        )
        url = f"/api/bookings/{booking.pk}"
        self.assertEqual(client_for(user).get(url).json()["id"], booking.pk)
        self.assertEqual(client_for(make_user()).get(url).status_code, 404)
        self.assertEqual(client_for().get(url).status_code, 401)
