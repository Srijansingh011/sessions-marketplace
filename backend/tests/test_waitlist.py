from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.db import connection
from django.test import TransactionTestCase
from django.utils import timezone

from apps.bookings.models import Booking
from apps.notifications.models import Notification
from apps.waitlist.models import WaitlistEntry
from apps.waitlist.services import WaitlistService
from apps.waitlist.tasks import sweep_waitlists

from .base import ApiTestCase, Helpers, client_for, make_session, make_user


def seat(user, session, status="confirmed", **extra):
    return Booking.objects.create(
        user=user, session=session, status=status, amount_paise=session.price_paise, **extra
    )


class WaitlistCase(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.session = make_session(capacity=1)
        self.holder = make_user()
        self.booking = seat(self.holder, self.session)
        self.first, self.second = make_user(), make_user()

    def join(self, user, session=None):
        return client_for(user).post(
            "/api/waitlist", {"session_id": (session or self.session).pk}
        )

    def book(self, user):
        return client_for(user).post("/api/bookings", {"session_id": self.session.pk})

    def cancel(self, user, booking_id):
        return client_for(user).post(f"/api/bookings/{booking_id}/cancel")

    def entry(self, user):
        return WaitlistEntry.objects.filter(user=user, session=self.session).latest("pk")

    def run_out(self, user):
        WaitlistEntry.objects.filter(pk=self.entry(user).pk).update(
            offer_expires_at=timezone.now() - timedelta(seconds=1)
        )

    def kinds(self, user):
        return list(Notification.objects.filter(user=user).values_list("kind", flat=True))

    def seats_left(self):
        return client_for().get(f"/api/sessions/{self.session.pk}").json()["seats_left"]


class JoinTests(WaitlistCase):
    def test_join_gives_a_place_in_line_once(self):
        self.assertEqual(self.join(self.first).json()["position"], 1)
        self.assertEqual(self.join(self.second).json()["position"], 2)
        self.assertEqual(self.join(self.first).json()["position"], 1)
        self.assertEqual(WaitlistEntry.objects.count(), 2)

    def test_who_cannot_join(self):
        self.assertError(self.join(self.holder), 409, "already_booked")
        self.assertError(self.join(self.session.creator), 403, "own_session")
        self.assertError(self.join(self.first, make_session()), 409, "seats_available")
        self.assertEqual(self.join(self.first, make_session(status="draft")).status_code, 404)
        self.assertEqual(client_for().post("/api/waitlist", {"session_id": 1}).status_code, 401)

    def test_leaving_moves_everyone_up(self):
        self.join(self.first)
        self.join(self.second)
        url = f"/api/waitlist/{self.session.pk}"
        self.assertEqual(client_for(self.first).delete(url).status_code, 204)
        self.assertEqual(client_for(self.first).delete(url).status_code, 404)
        self.assertEqual(client_for(self.second).get("/api/waitlist").json()[0]["position"], 1)


class OfferTests(WaitlistCase):
    def setUp(self):
        super().setUp()
        self.join(self.first)
        self.join(self.second)

    def test_cancelling_offers_the_seat_to_the_first_person_only(self):
        self.cancel(self.holder, self.booking.pk)
        self.assertEqual(self.entry(self.first).status, "offered")
        self.assertEqual(self.entry(self.second).status, "waiting")
        self.assertEqual(self.kinds(self.first), ["seat_offered"])
        self.assertEqual(self.seats_left(), 0)

    def test_nobody_else_can_take_an_offered_seat(self):
        self.cancel(self.holder, self.booking.pk)
        self.assertError(self.book(self.second), 409, "sold_out")
        self.assertError(self.book(make_user()), 409, "sold_out")
        self.assertEqual(self.book(self.first).json()["status"], "confirmed")
        self.assertEqual(self.entry(self.first).status, "claimed")

    def test_an_unclaimed_offer_moves_to_the_next_person(self):
        self.cancel(self.holder, self.booking.pk)
        self.run_out(self.first)
        self.assertError(self.book(self.first), 409, "sold_out")  # too late
        sweep_waitlists()
        self.assertEqual(self.entry(self.first).status, "missed")
        self.assertEqual(self.entry(self.second).status, "offered")
        self.assertEqual(self.kinds(self.first), ["offer_missed", "seat_offered"])
        sweep_waitlists()  # nothing changes and nobody is told twice
        self.assertEqual(self.kinds(self.second), ["seat_offered"])

    def test_passing_on_an_offer_moves_it_on_at_once(self):
        self.cancel(self.holder, self.booking.pk)
        client_for(self.first).delete(f"/api/waitlist/{self.session.pk}")
        self.assertEqual(self.entry(self.second).status, "offered")

    def test_the_seat_is_public_again_once_the_line_is_empty(self):
        self.cancel(self.holder, self.booking.pk)
        for user in (self.first, self.second):
            self.run_out(user)
            sweep_waitlists()
        self.assertEqual(self.seats_left(), 1)
        self.assertEqual(self.book(make_user()).status_code, 201)

    def test_extra_capacity_goes_to_the_line_and_cannot_drop_below_offers(self):
        client = client_for(self.session.creator)
        url = f"/api/creator/sessions/{self.session.pk}"
        body = client.patch(url, {"capacity": 2}).json()
        self.assertEqual((body["seats_taken"], body["waitlist_size"]), (1, 1))
        self.assertEqual(self.entry(self.first).status, "offered")
        self.assertError(client.patch(url, {"capacity": 1}), 409, "capacity_too_low")

    def test_booking_uses_up_the_offer_even_when_there_is_room(self):
        client_for(self.session.creator).patch(
            f"/api/creator/sessions/{self.session.pk}", {"capacity": 5}
        )
        self.assertEqual(self.book(self.first).status_code, 201)
        self.assertEqual(self.entry(self.first).status, "claimed")
        self.assertEqual(self.seats_left(), 2)  # 5 seats, 2 booked, 1 still offered

    def test_an_offer_never_outlasts_the_start(self):
        start = timezone.now() + timedelta(minutes=3)
        type(self.session).objects.filter(pk=self.session.pk).update(starts_at=start)
        self.cancel(self.holder, self.booking.pk)
        self.assertEqual(self.entry(self.first).offer_expires_at, start)

    def test_cancelled_and_started_sessions_close_the_line(self):
        client_for(self.session.creator).post(f"/api/creator/sessions/{self.session.pk}/cancel")
        self.assertEqual(self.entry(self.first).status, "closed")
        self.assertEqual(self.kinds(self.first), ["session_cancelled"])
        self.assertEqual(self.kinds(self.holder), ["session_cancelled"])

        other = make_session(capacity=1)
        seat(self.holder, other)
        self.join(self.second, other)
        type(other).objects.filter(pk=other.pk).update(starts_at=timezone.now())
        sweep_waitlists()
        self.assertEqual(WaitlistEntry.objects.get(session=other).status, "closed")


class PaidWaitlistTests(WaitlistCase):
    def setUp(self):
        super().setUp()
        self.session = make_session(capacity=1, price_paise=50000)
        self.hold = seat(
            self.holder, self.session, "pending",
            hold_expires_at=timezone.now() + timedelta(minutes=5),
        )
        self.join(self.first)

    def lapse(self, user):
        Booking.objects.filter(user=user, session=self.session).update(
            hold_expires_at=timezone.now() - timedelta(seconds=1)
        )

    def test_an_unpaid_hold_that_lapses_is_offered(self):
        sweep_waitlists()
        self.assertEqual(self.entry(self.first).status, "waiting")
        self.lapse(self.holder)
        sweep_waitlists()
        self.assertEqual(self.entry(self.first).status, "offered")

    def test_claiming_holds_the_seat_for_payment_then_moves_on(self):
        self.join(self.second)
        self.lapse(self.holder)
        sweep_waitlists()
        self.assertEqual(self.book(self.first).json()["status"], "pending")
        self.lapse(self.first)
        sweep_waitlists()
        self.assertEqual(self.entry(self.second).status, "offered")

    def test_a_late_payment_cannot_take_an_offered_seat(self):
        client = client_for(self.holder)
        order = client.post(f"/api/bookings/{self.hold.pk}/checkout").json()["order_id"]
        self.lapse(self.holder)
        sweep_waitlists()
        payment_id = self.razorpay.pay(order, 50000)
        with patch("apps.payments.gateway.RazorpayGateway.checkout_signature_valid", return_value=True):
            body = client.post(
                "/api/payments/verify",
                {
                    "razorpay_order_id": order,
                    "razorpay_payment_id": payment_id,
                    "razorpay_signature": "0" * 64,
                },
            ).json()
        self.assertEqual((body["status"], body["refund_status"]), ("expired", "refunded"))
        self.assertEqual(self.entry(self.first).status, "offered")


class NotificationTests(WaitlistCase):
    def test_feed_is_private_and_can_be_marked_read(self):
        self.join(self.first)
        self.cancel(self.holder, self.booking.pk)
        client = client_for(self.first)
        feed = client.get("/api/notifications").json()
        self.assertEqual((feed["unread"], feed["results"][0]["kind"]), (1, "seat_offered"))
        self.assertEqual(client_for(self.second).get("/api/notifications").json()["results"], [])
        up_to = feed["results"][0]["id"]
        client_for(self.second).post("/api/notifications/read", {"up_to": up_to})
        self.assertEqual(client.get("/api/notifications").json()["unread"], 1)
        client.post("/api/notifications/read", {"up_to": up_to})
        self.assertEqual(client.get("/api/notifications").json()["unread"], 0)

    def test_emails_go_out_after_commit_and_a_broken_queue_does_not_undo_anything(self):
        self.join(self.first)
        self.join(self.second)
        with self.captureOnCommitCallbacks(execute=True):
            self.cancel(self.holder, self.booking.pk)
        self.assertEqual(mail.outbox[0].to, [self.first.email])
        self.assertIn(f"/sessions/{self.session.pk}", mail.outbox[0].body)

        broken = patch(
            "apps.notifications.tasks.send_notification_email.apply_async", side_effect=OSError
        )
        with broken, self.captureOnCommitCallbacks(execute=True):
            client_for(self.first).delete(f"/api/waitlist/{self.session.pk}")
        self.assertEqual(self.entry(self.second).status, "offered")


class ParallelTests(Helpers, TransactionTestCase):
    def run_all(self, jobs):
        def call(job):
            try:
                return job()
            finally:
                connection.close()

        with ThreadPoolExecutor(len(jobs)) as pool:
            return [future.result() for future in [pool.submit(call, job) for job in jobs]]

    def test_cancelling_sweeping_and_grabbing_at_once_never_oversells(self):
        session = make_session(capacity=3)
        holders = [make_user() for _ in range(3)]
        bookings = [seat(user, session) for user in holders]
        line = [make_user() for _ in range(5)]
        for user in line:
            client_for(user).post("/api/waitlist", {"session_id": session.pk})
        outsiders = [make_user() for _ in range(5)]

        def book(user):
            return client_for(user).post("/api/bookings", {"session_id": session.pk}).status_code

        cancels = [
            lambda u=u, b=b: client_for(u).post(f"/api/bookings/{b.pk}/cancel").status_code
            for u, b in zip(holders, bookings)
        ]
        grabs = [lambda u=u: book(u) for u in outsiders]
        codes = self.run_all([*cancels, *grabs, *[WaitlistService().sweep] * 2])
        self.assertEqual(codes[:3], [200] * 3)
        self.assertEqual(codes[3:8], [409] * 5)  # outsiders never beat the line

        offered = WaitlistEntry.objects.filter(status="offered").values_list("user_id", flat=True)
        self.assertEqual(sorted(offered), sorted(u.pk for u in line[:3]))
        self.assertEqual(Notification.objects.filter(kind="seat_offered").count(), 3)

        codes = self.run_all([lambda u=u: book(u) for u in [*line, *outsiders]])
        self.assertEqual((codes.count(201), codes.count(409)), (3, 7))
        confirmed = Booking.objects.filter(session=session, status="confirmed")
        self.assertEqual(set(confirmed.values_list("user_id", flat=True)), {u.pk for u in line[:3]})

    def test_joining_twice_at_once_keeps_one_place(self):
        session = make_session(capacity=1)
        seat(make_user(), session)
        user = make_user()
        join = lambda: client_for(user).post("/api/waitlist", {"session_id": session.pk}).status_code
        self.assertEqual(self.run_all([join] * 4), [201] * 4)
        self.assertEqual(WaitlistEntry.objects.count(), 1)
