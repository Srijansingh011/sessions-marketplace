"""Settings that only matter on hosts other than our own Docker Compose setup."""

from unittest.mock import MagicMock

from django.conf import settings
from django.test import RequestFactory, SimpleTestCase, override_settings

from apps.core.storage import ObjectStorage, media_url
from apps.core.throttling import client_ip


class ClientIpTests(SimpleTestCase):
    def ip(self, **headers):
        return client_ip(RequestFactory().get("/", **headers))

    def test_nginx_header_is_used_without_a_secret(self):
        self.assertEqual(self.ip(HTTP_X_REAL_IP="203.0.113.7"), "203.0.113.7")

    @override_settings(PROXY_SECRET="s3cret")
    def test_forged_header_is_ignored_when_a_secret_is_set(self):
        self.assertEqual(self.ip(HTTP_X_REAL_IP="203.0.113.7"), "direct")
        self.assertEqual(
            self.ip(HTTP_X_REAL_IP="203.0.113.7", HTTP_X_PROXY_SECRET="wrong"), "direct"
        )
        self.assertEqual(
            self.ip(HTTP_X_REAL_IP="203.0.113.7", HTTP_X_PROXY_SECRET="s3cret"), "203.0.113.7"
        )


class HostedBucketTests(SimpleTestCase):
    @override_settings(STORAGE={**settings.STORAGE, "public_url": "https://files.example/media"})
    def test_images_load_from_the_public_address_and_the_policy_is_left_alone(self):
        self.assertEqual(media_url("covers/a.webp"), "https://files.example/media/covers/a.webp")
        self.assertEqual(media_url(""), "")
        storage = ObjectStorage()
        storage.client = MagicMock()
        storage.ensure_bucket()
        storage.client.head_bucket.assert_called_once()
        storage.client.create_bucket.assert_not_called()
        storage.client.put_bucket_policy.assert_not_called()
