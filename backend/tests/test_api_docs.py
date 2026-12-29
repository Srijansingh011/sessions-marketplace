from apps.core.api_docs import OPERATIONS

from .base import ApiTestCase, api_operations, client_for


class ApiDocsTests(ApiTestCase):
    def test_every_endpoint_is_documented(self):
        self.assertEqual({f"{method} {path}" for path, method in api_operations()}, set(OPERATIONS))

    def test_reference_is_served(self):
        schema = client_for().get("/api/schema")
        self.assertEqual(schema.status_code, 200)
        self.assertIn("/api/bookings/{booking_id}/cancel", schema.data["paths"])
        self.assertContains(client_for().get("/api/docs"), "swagger-ui")
