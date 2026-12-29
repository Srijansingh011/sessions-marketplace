"""Payments and refunds. Network calls to Razorpay never happen while holding row locks,
except a refund, which locks only its own payment row so it can't be sent twice."""

import json
import logging
import re

from django.db import transaction
from django.utils import timezone

from apps.bookings.models import Booking
from apps.bookings.repositories import BookingRepository
from apps.bookings.services import BookingService
from apps.catalog.models import Session
from apps.catalog.repositories import SessionRepository
from apps.core.exceptions import Conflict, DomainError, NotFound, Unauthorized
from apps.waitlist.repositories import WaitlistRepository

from .gateway import GatewayError, RazorpayGateway
from .models import Payment
from .repositories import PaymentRepository

logger = logging.getLogger(__name__)
CURRENCY = "INR"
PAYMENT_ID = re.compile(r"^pay_[A-Za-z0-9]+$")


class RefundService:
    def __init__(self, payments=None, gateway=None):
        self.payments = payments or PaymentRepository()
        self.gateway = gateway or RazorpayGateway()

    def request(self, booking):
        """Mark for refund, inside the transaction that cancels the booking."""
        for payment in self.payments.lock_paid(booking):
            self.payments.update(payment, status=Payment.Status.REFUND_PENDING)

    def process_pending(self, **filters):
        """Send marked refunds. Failures stay marked; `process_refunds` retries them."""
        done = 0
        for pk in self.payments.awaiting_refund(**filters):
            try:
                done += self._refund(pk)
            except DomainError:
                logger.exception("Refund for payment %s failed; it will be retried", pk)
        return done

    @transaction.atomic
    def _refund(self, pk):
        payment = self.payments.lock(pk)
        if payment.status != Payment.Status.REFUND_PENDING:
            return 0
        try:
            refund_id = self.gateway.refund(payment.payment_id, payment.amount_paise)["id"]
        except GatewayError:
            # An earlier attempt may have worked even though we never saw the answer.
            remote = self.gateway.fetch_payment(payment.payment_id)
            if remote.get("amount_refunded", 0) < payment.amount_paise:
                raise
            refund_id = payment.refund_id
        self.payments.update(payment, status=Payment.Status.REFUNDED, refund_id=refund_id)
        return 1


class PaymentService:
    def __init__(self, payments=None, bookings=None, sessions=None, gateway=None):
        self.payments = payments or PaymentRepository()
        self.bookings = bookings or BookingRepository()
        self.sessions = sessions or SessionRepository()
        self.gateway = gateway or RazorpayGateway()
        self.refunds = RefundService(self.payments, self.gateway)

    def checkout(self, user, booking_id):
        """Return what Razorpay Checkout needs, reusing an unpaid order if there is one."""
        self.gateway.ensure_configured()
        booking = BookingService(self.bookings, self.sessions).get(user, booking_id)
        if booking.status != Booking.Status.PENDING or booking.hold_expires_at <= timezone.now():
            raise Conflict("This booking is no longer awaiting payment.", "not_payable")

        payment = self.payments.open_for(booking)
        if payment is None:
            order = self.gateway.create_order(
                booking.amount_paise, CURRENCY, f"booking-{booking.pk}"
            )
            payment = self.payments.create(
                booking=booking,
                order_id=order["id"],
                amount_paise=booking.amount_paise,
                currency=CURRENCY,
            )
        seconds_left = int((booking.hold_expires_at - timezone.now()).total_seconds())
        return {
            "key_id": self.gateway.key_id,
            "order_id": payment.order_id,
            "amount": payment.amount_paise,
            "currency": payment.currency,
            "description": booking.session.title,
            "timeout": max(seconds_left, 30),
        }

    def verify(self, user, order_id, payment_id, signature):
        """Handle the browser's success callback. Its word is never trusted unsigned."""
        payment = self.payments.by_order(order_id)
        if payment is None or payment.booking.user_id != user.pk:
            raise NotFound("This payment does not exist.")
        self.gateway.ensure_configured()
        if not self.gateway.checkout_signature_valid(order_id, payment_id, signature):
            raise DomainError("The payment could not be verified.", "bad_signature")
        self._settle(payment, payment_id)
        return BookingService(self.bookings, self.sessions).get(user, payment.booking_id)

    def handle_webhook(self, raw_body, signature):
        """Covers buyers who pay and close the tab before the browser reports back."""
        if not self.gateway.webhook_signature_valid(raw_body, signature):
            raise Unauthorized("Invalid webhook signature.")
        event = json.loads(raw_body)
        if event.get("event") not in {"payment.authorized", "payment.captured", "order.paid"}:
            return
        entity = event["payload"]["payment"]["entity"]
        payment = self.payments.by_order(entity.get("order_id") or "")
        if payment is not None:  # Other products may share the same Razorpay account.
            self._settle(payment, entity["id"])

    def _settle(self, payment, payment_id):
        if not PAYMENT_ID.match(payment_id):
            raise DomainError("The payment could not be verified.", "bad_payment")
        if payment.status == Payment.Status.CREATED:
            self._ensure_captured(payment, payment_id)
        self._record(payment, payment_id)
        self.refunds.process_pending(booking_id=payment.booking_id)

    def _ensure_captured(self, payment, payment_id):
        remote = self.gateway.fetch_payment(payment_id)
        matches = (
            remote.get("order_id") == payment.order_id
            and remote.get("amount") == payment.amount_paise
            and remote.get("currency") == payment.currency
        )
        if not matches:
            raise DomainError("The payment does not match this booking.", "bad_payment")
        if remote["status"] == "authorized":
            try:
                remote = self.gateway.capture(payment_id, payment.amount_paise, payment.currency)
            except GatewayError:
                # The browser and the webhook can race to capture: check who won.
                remote = self.gateway.fetch_payment(payment_id)
        if remote["status"] != "captured":
            raise DomainError("The payment has not completed.", "payment_incomplete")

    @transaction.atomic
    def _record(self, payment, payment_id):
        session = self.sessions.lock(payment.booking.session_id)
        booking = self.bookings.lock(payment.booking_id)
        payment = self.payments.lock(payment.pk)
        if payment.status != Payment.Status.CREATED:
            return  # Already recorded by the other of browser / webhook.
        if self._can_confirm(session, booking):
            self.bookings.set_status(booking, Booking.Status.CONFIRMED)
            status = Payment.Status.PAID
        else:
            # Paid too late (seat gone, or cancelled): the money goes straight back.
            if booking.status == Booking.Status.PENDING:
                self.bookings.set_status(booking, Booking.Status.EXPIRED)
            status = Payment.Status.REFUND_PENDING
        self.payments.update(payment, payment_id=payment_id, status=status)

    def _can_confirm(self, session, booking):
        if session.status != Session.Status.PUBLISHED or session.starts_at <= timezone.now():
            return False
        if booking.status == Booking.Status.EXPIRED:
            # The hold lapsed during payment. Restore it unless they booked again since.
            if self.bookings.live(booking.user, session):
                return False
        elif booking.status != Booking.Status.PENDING:
            return False
        # A seat already offered to someone on the waitlist is no longer free.
        taken = self.bookings.seats_taken(session, exclude_id=booking.pk)
        offered = WaitlistRepository().open_offers(session, exclude_user=booking.user)
        return taken + offered < session.capacity
