"""Thin Razorpay REST client. The rest of the app never talks to Razorpay directly."""

import hashlib
import hmac

import requests
from django.conf import settings

from apps.core.exceptions import ServiceUnavailable


class GatewayError(ServiceUnavailable):
    code = "payment_gateway_error"


def _signature_matches(secret, message, signature):
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.encode())


class RazorpayGateway:
    def __init__(self):
        conf = settings.RAZORPAY
        self.key_id = conf["key_id"]
        self._key_secret = conf["key_secret"]
        self._webhook_secret = conf["webhook_secret"]
        self._api_url = conf["api_url"]

    def ensure_configured(self):
        if not (self.key_id and self._key_secret):
            raise ServiceUnavailable("Payments are not configured yet.", "payments_unconfigured")

    def create_order(self, amount, currency, receipt):
        body = {"amount": amount, "currency": currency, "receipt": receipt}
        return self._call("POST", "/orders", json=body)

    def fetch_payment(self, payment_id):
        return self._call("GET", f"/payments/{payment_id}")

    def capture(self, payment_id, amount, currency):
        body = {"amount": amount, "currency": currency}
        return self._call("POST", f"/payments/{payment_id}/capture", json=body)

    def refund(self, payment_id, amount):
        return self._call("POST", f"/payments/{payment_id}/refund", json={"amount": amount})

    def checkout_signature_valid(self, order_id, payment_id, signature):
        return _signature_matches(
            self._key_secret, f"{order_id}|{payment_id}".encode(), signature
        )

    def webhook_signature_valid(self, raw_body, signature):
        return bool(self._webhook_secret) and _signature_matches(
            self._webhook_secret, raw_body, signature
        )

    def _call(self, method, path, **kwargs):
        self.ensure_configured()
        try:
            response = requests.request(
                method,
                f"{self._api_url}{path}",
                auth=(self.key_id, self._key_secret),
                timeout=15,
                **kwargs,
            )
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise GatewayError("Could not reach Razorpay. Please try again.") from exc
        if not response.ok:
            reason = payload.get("error", {}).get("description", "The payment request failed.")
            raise GatewayError(f"Razorpay: {reason}")
        return payload
