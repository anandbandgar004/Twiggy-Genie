from django.test import TestCase
from rest_framework.test import APIClient


class HealthCheckTests(TestCase):
    def test_health_endpoint_responds(self):
        client = APIClient()
        response = client.get("/api/health/")
        self.assertIn(response.status_code, (200, 503))
        data = response.json()
        self.assertIn("status", data)
        self.assertIn("mongodb", data)
        self.assertEqual(data["service"], "twiggy-genie-backend")
