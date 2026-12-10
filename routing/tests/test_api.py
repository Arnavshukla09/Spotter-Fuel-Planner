from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from routing.models import FuelStation
from routing.services.providers import Place, Route


class RoutePlanApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        FuelStation.objects.create(
            source_row_key="test:1",
            source_station_id="station-1",
            name="Test Fuel",
            address="1 Main St",
            city="New York",
            state="NY",
            rack_id="1",
            price_per_gallon="3.25",
            latitude=40.5,
            longitude=-73.5,
        )
        self.start = Place("New York, NY", 40.7, -74.0)
        self.finish = Place("Albany, NY", 42.65, -73.75)
        self.route = Route(
            100_000,
            5_000,
            {"type": "LineString", "coordinates": [[-74.0, 40.7], [-73.5, 40.5], [-73.75, 42.65]]},
        )

    @patch("routing.api.views.OsrmProvider.route")
    @patch("routing.api.views.NominatimProvider.geocode")
    def test_uncached_request_calls_routing_provider_once_and_reuses_cached_route(self, geocode, route):
        geocode.side_effect = [self.start, self.finish]
        route.return_value = self.route
        payload = {"start": "New York, NY", "finish": "Albany, NY"}

        first = self.client.post("/api/v1/route-plans/", payload, format="json")
        second = self.client.post("/api/v1/route-plans/", payload, format="json")

        self.assertEqual(first.status_code, 200, first.content)
        self.assertEqual(second.status_code, 200, second.content)
        self.assertEqual(route.call_count, 1)
        self.assertFalse(first.data["meta"]["route_cache_hit"])
        self.assertTrue(second.data["meta"]["route_cache_hit"])
        self.assertEqual(first.data["route"]["geometry"]["type"], "LineString")

    def test_invalid_request_is_rejected_without_provider_calls(self):
        response = self.client.post("/api/v1/route-plans/", {"start": "New York, NY"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_homepage_redirects_to_route_planner_demo(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/demo/", fetch_redirect_response=True)
