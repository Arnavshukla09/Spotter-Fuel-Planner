from dataclasses import dataclass
from typing import Protocol

import httpx
from django.conf import settings


@dataclass(frozen=True)
class Place:
    label: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Route:
    distance_meters: float
    duration_seconds: float
    geometry: dict


class LocationProvider(Protocol):
    def geocode(self, query: str) -> Place: ...


class RoutingProvider(Protocol):
    def route(self, start: Place, finish: Place) -> Route: ...


class NominatimProvider:
    def geocode(self, query: str) -> Place:
        response = httpx.get(
            f"{settings.GEOCODING_BASE_URL}/search",
            params={"q": f"{query}, USA", "format": "jsonv2", "limit": 1, "countrycodes": "us"},
            headers={"User-Agent": "spotter-fuel-planner/1.0"},
            timeout=settings.EXTERNAL_HTTP_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        matches = response.json()
        if not matches:
            raise LookupError(f"Could not locate {query!r} in the USA")
        item = matches[0]
        latitude, longitude = float(item["lat"]), float(item["lon"])
        if not 17 <= latitude <= 72 or not -180 <= longitude <= -66:
            raise LookupError(f"Could not locate {query!r} in the USA")
        return Place(item.get("display_name", query), latitude, longitude)


class OsrmProvider:
    def route(self, start: Place, finish: Place) -> Route:
        coordinates = f"{start.longitude},{start.latitude};{finish.longitude},{finish.latitude}"
        response = httpx.get(
            f"{settings.ROUTING_BASE_URL}/route/v1/driving/{coordinates}",
            params={"overview": "full", "geometries": "geojson"},
            timeout=settings.EXTERNAL_HTTP_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("code") != "Ok" or not payload.get("routes"):
            raise LookupError("The routing provider returned no route")
        item = payload["routes"][0]
        return Route(item["distance"], item["duration"], item["geometry"])
