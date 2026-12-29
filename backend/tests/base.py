from datetime import timedelta
from itertools import count
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from drf_spectacular.generators import EndpointEnumerator
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Session
from apps.core.redis import get_redis
from apps.payments.gateway import GatewayError, RazorpayGateway
from config.celery import app as celery_app

# Run jobs in the test itself, never in the live worker, which uses the real database.
celery_app.conf.task_always_eager = True

_ids = count(1)
RAZORPAY = {
    "key_id": "rzp_test_unit",
    "key_secret": "unit-secret",
    "webhook_secret": "unit-webhook",
    "api_url": "http://razorpay.invalid",
}


class FakeRazorpay:
    """Stands in for Razorpay's HTTP API; signatures still run through the real code."""

    def __init__(self):
        self.payments = {}
        self.refunds = []
        self.refunds_fail = False

    def call(self, method, path, json=None):
        parts = path.strip("/").split("/")
        if parts == ["orders"]:
            return {"id": f"order_{next(_ids)}"}
        payment = self.payments[parts[1]]
        if parts[-1] == "capture":
            payment["status"] = "captured"
        elif parts[-1] == "refund":
            if self.refunds_fail:
                raise GatewayError("down")
            self.refunds.append(parts[1])
            return {"id": f"rfnd_{next(_ids)}"}
        return payment

    def pay(self, order_id, amount, status="captured"):
        payment_id = f"pay_{next(_ids)}"
        self.payments[payment_id] = {
            "id": payment_id,
            "order_id": order_id,
            "amount": amount,
            "currency": "INR",
            "status": status,
        }
        return payment_id


def make_user(role=User.Role.USER, **extra):
    n = next(_ids)
    return User.objects.create_user(email=f"u{n}@example.com", name=f"User {n}", role=role, **extra)


def make_session(creator=None, **extra):
    fields = {
        "title": "Morning sit",
        "summary": "A short summary",
        "description": "A longer description of it",
        "category": "meditation",
        "starts_at": timezone.now() + timedelta(days=1),
        "duration_minutes": 60,
        "capacity": 2,
        "price_paise": 0,
        "meeting_url": "https://meet.example/room",
        "status": "published",
        **extra,
    }
    fields["ends_at"] = fields["starts_at"] + timedelta(minutes=fields["duration_minutes"])
    return Session.objects.create(creator=creator or make_user(User.Role.CREATOR), **fields)


def client_for(user=None):
    client = APIClient()
    if user:
        client.force_authenticate(user)
    return client


def api_operations():
    """Every (path, method) the API answers, read from the URL map."""
    for path, _, method, _ in EndpointEnumerator().get_api_endpoints():
        if path not in ("/api/docs", "/api/schema"):
            yield path, method


class Helpers:
    def setUp(self):
        for key in get_redis().scan_iter("bucket:*"):
            get_redis().delete(key)
        self.razorpay = FakeRazorpay()
        settings_patch = override_settings(RAZORPAY=RAZORPAY)
        settings_patch.enable()
        self.addCleanup(settings_patch.disable)
        api = patch.object(
            RazorpayGateway, "_call", lambda _, method, path, **kw: self.razorpay.call(method, path, **kw)
        )
        api.start()
        self.addCleanup(api.stop)

    def assertError(self, response, status, code):
        self.assertEqual(response.status_code, status, response.content)
        self.assertEqual(response.json()["error"]["code"], code)


class ApiTestCase(Helpers, TestCase):
    pass
