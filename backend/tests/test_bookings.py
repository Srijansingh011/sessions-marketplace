import hashlib
import hmac
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase
from django.utils import timezone

from apps.bookings.models import Booking
from apps.payments.models import Payment

from .base import RAZORPAY, ApiTestCase, Helpers, client_for, make_session, make_user


def sign(secret, message):
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


class FreeBookingTests(ApiTestCase):
    def test_book_view_and_cancel(self):
        session = make_session(capacity=1)
        client = client_for(make_user())
        booked = client.post("/api/bookings", {"session_id": session.pk})
        self.assertEqual(booked.json()["status"], "confirmed")
        self.assertEqual(booked.json()["meeting_url"], "https://meet.example/room")
        self.assertEqual(client_for().get(f"/api/sessions/{session.pk}").json()["seats_left"], 0)
        self.assertEqual(client.get("/api/bookings?scope=active").json()["count"], 1)

        again = client.post("/api/bookings", {"session_id": session.pk})
        self.assertError(again, 409, "already_booked")
        other = client_for(make_user()).post("/api/bookings", {"session_id": session.pk})
        self.assertError(other, 409, "sold_out")

        cancelled = client.post(f"/api/bookings/{booked.json()['id']}/cancel").json()
        self.assertEqual((cancelled["status"], cancelled["meeting_url"]), ("cancelled", ""))
        self.assertEqual(client.get("/api/bookings?scope=past").json()["count"], 1)
        self.assertEqual(client_for().get(f"/api/sessions/{session.pk}").json()["seats_left"], 1)

    def test_bookings_are_private(self):
        booking = Booking.objects.create(
            user=make_user(), session=make_session(), status="confirmed", amount_paise=0
        )
        stranger = client_for(make_user())
        self.assertEqual(stranger.post(f"/api/bookings/{booking.pk}/cancel").status_code, 404)
        self.assertEqual(stranger.get("/api/bookings").json()["count"], 0)

    def test_unbookable_sessions(self):
        session = make_session()
        own = client_for(session.creator).post("/api/bookings", {"session_id": session.pk})
        self.assertError(own, 403, "own_session")
        client = client_for(make_user())
        started = make_session(starts_at=timezone.now() - timedelta(minutes=1))
        self.assertError(
            client.post("/api/bookings", {"session_id": started.pk}), 409, "already_started"
        )


class PaidBookingTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.session = make_session(price_paise=50000, capacity=1)
        self.user = make_user()
        self.client = client_for(self.user)

    def book(self):
        booking = self.client.post("/api/bookings", {"session_id": self.session.pk}).json()
        order = self.client.post(f"/api/bookings/{booking['id']}/checkout").json()
        return Booking.objects.get(pk=booking["id"]), order

    def verify(self, order_id, payment_id, signature=None, client=None):
        valid = sign(RAZORPAY["key_secret"], f"{order_id}|{payment_id}".encode())
        body = {
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature or valid,
        }
        return (client or self.client).post("/api/payments/verify", body)

    def webhook(self, order_id, payment_id, secret=RAZORPAY["webhook_secret"]):
        entity = {"id": payment_id, "order_id": order_id}
        body = json.dumps(
            {"event": "payment.captured", "payload": {"payment": {"entity": entity}}}
        ).encode()
        return client_for().post(
            "/api/payments/webhook", body, content_type="application/json",
            headers={"X-Razorpay-Signature": sign(secret, body)},
        )

    def test_pay_confirms_and_cancel_refunds(self):
        booking, order = self.book()
        self.assertEqual((booking.status, order["amount"]), ("pending", 50000))
        payment_id = self.razorpay.pay(order["order_id"], 50000, status="authorized")
        self.assertEqual(self.verify(order["order_id"], payment_id).json()["status"], "confirmed")
        self.assertEqual(self.razorpay.payments[payment_id]["status"], "captured")
        cancelled = self.client.post(f"/api/bookings/{booking.pk}/cancel").json()
        self.assertEqual(cancelled["refund_status"], "refunded")
        self.assertEqual(self.razorpay.refunds, [payment_id])

    def test_forged_or_mismatched_payments_never_confirm(self):
        booking, order = self.book()
        good = self.razorpay.pay(order["order_id"], 50000)
        cheap = self.razorpay.pay(order["order_id"], 100)
        failed = self.razorpay.pay(order["order_id"], 50000, status="failed")
        self.assertError(self.verify(order["order_id"], good, "0" * 64), 400, "bad_signature")
        self.assertError(self.verify(order["order_id"], cheap), 400, "bad_payment")
        self.assertError(self.verify(order["order_id"], failed), 400, "payment_incomplete")
        stranger = client_for(make_user())
        self.assertEqual(self.verify(order["order_id"], good, client=stranger).status_code, 404)
        self.assertEqual(self.webhook(order["order_id"], good, secret="wrong").status_code, 401)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "pending")

    def test_webhook_confirms_and_is_idempotent(self):
        booking, order = self.book()
        payment_id = self.razorpay.pay(order["order_id"], 50000)
        for _ in range(2):
            self.assertEqual(self.webhook(order["order_id"], payment_id).status_code, 200)
        self.assertEqual(self.verify(order["order_id"], payment_id).json()["status"], "confirmed")
        self.assertEqual(self.razorpay.refunds, [])

    def test_checkout_resumes_the_same_order(self):
        booking, order = self.book()
        again, second = self.book()
        self.assertEqual((again.pk, second["order_id"]), (booking.pk, order["order_id"]))

    def lapse(self, booking):
        Booking.objects.filter(pk=booking.pk).update(
            hold_expires_at=timezone.now() - timedelta(seconds=1)
        )

    def test_late_payment_is_honoured_if_the_seat_is_still_free(self):
        booking, order = self.book()
        self.lapse(booking)
        self.client.get("/api/bookings")  # sweeps the hold to "expired"
        payment_id = self.razorpay.pay(order["order_id"], 50000)
        self.assertEqual(self.verify(order["order_id"], payment_id).json()["status"], "confirmed")

    def test_late_payment_is_refunded_if_the_seat_went(self):
        booking, order = self.book()
        self.lapse(booking)
        rival = client_for(make_user()).post("/api/bookings", {"session_id": self.session.pk})
        self.assertEqual(rival.status_code, 201)
        payment_id = self.razorpay.pay(order["order_id"], 50000)
        body = self.verify(order["order_id"], payment_id).json()
        self.assertEqual((body["status"], body["refund_status"]), ("expired", "refunded"))
        self.assertEqual(self.razorpay.refunds, [payment_id])

    def test_creator_cancelling_refunds_everyone_and_failures_are_retried(self):
        booking, order = self.book()
        payment_id = self.razorpay.pay(order["order_id"], 50000)
        self.verify(order["order_id"], payment_id)
        self.razorpay.refunds_fail = True
        url = f"/api/creator/sessions/{self.session.pk}/cancel"
        response = client_for(self.session.creator).post(url)
        self.assertEqual(response.json()["status"], "cancelled")
        self.assertEqual(Payment.objects.get().status, "refund_pending")
        self.razorpay.refunds_fail = False
        call_command("process_refunds", stdout=open("/dev/null", "w"))
        call_command("process_refunds", stdout=open("/dev/null", "w"))
        self.assertEqual(Payment.objects.get().status, "refunded")
        self.assertEqual(self.razorpay.refunds, [payment_id])

    def test_creator_overview_counts_confirmed_only(self):
        booking, order = self.book()
        creator = client_for(self.session.creator)
        self.assertEqual(creator.get("/api/creator/overview").json()["revenue_paise"], 0)
        self.verify(order["order_id"], self.razorpay.pay(order["order_id"], 50000))
        self.assertEqual(
            creator.get("/api/creator/overview").json(),
            {"bookings": 1, "guests": 1, "revenue_paise": 50000, "upcoming_sessions": 1},
        )
        guest = creator.get("/api/creator/bookings").json()["results"][0]["guest"]
        self.assertNotIn("email", guest)


class LastSeatTests(Helpers, TransactionTestCase):
    def test_two_people_after_the_last_seat(self):
        self.assertEqual(self.race(seats=1, people=2), (1, 1))

    def test_parallel_requests_cannot_oversell(self):
        self.assertEqual(self.race(seats=3, people=12), (3, 9))

    def race(self, seats, people):
        session = make_session(capacity=seats)
        users = [make_user() for _ in range(people)]

        def book(user):
            try:
                return client_for(user).post("/api/bookings", {"session_id": session.pk}).status_code
            finally:
                connection.close()

        with ThreadPoolExecutor(people) as pool:
            codes = list(pool.map(book, users))
        return codes.count(201), codes.count(409)
