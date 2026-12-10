import hashlib

import httpx
from django.conf import settings
from django.core.cache import cache
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import FuelStation
from ..services.fuel_planner import NoFeasiblePlan, plan_fuel_stops
from ..services.providers import NominatimProvider, OsrmProvider
from ..services.station_repository import route_station_observations
from .serializers import RoutePlanRequestSerializer


class RoutePlanView(APIView):
    @extend_schema(request=RoutePlanRequestSerializer, responses={200: dict})
    def post(self, request):
        serializer = RoutePlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            if not FuelStation.objects.filter(latitude__isnull=False, longitude__isnull=False).exists():
                return Response(
                    {
                        "detail": "No fuel station coordinates are available. Run the geocode_stations management command first."
                    },
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            start = _cached_geocode(data["start"])
            finish = _cached_geocode(data["finish"])
            cache_key = f"route:{start.latitude:.5f}:{start.longitude:.5f}:{finish.latitude:.5f}:{finish.longitude:.5f}"
            route = cache.get(cache_key)
            cache_hit = route is not None
            if not cache_hit:
                route = OsrmProvider().route(start, finish)
                cache.set(cache_key, route, timeout=settings.ROUTE_CACHE_TTL_SECONDS)
            route_miles = route.distance_meters / 1609.344
            candidates = route_station_observations(route.geometry, route_miles, data["corridor_miles"])
            plan = plan_fuel_stops(candidates, route_miles, initial_fuel_gallons=data["initial_fuel_gallons"])
        except NoFeasiblePlan as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except LookupError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return Response(
                {"detail": "A location or routing provider is temporarily unavailable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        stops = []
        for item in plan["stops"]:
            station = item.pop("station")
            stops.append(
                {
                    **item,
                    "station_id": station.source_station_id,
                    "name": station.name,
                    "address": station.address,
                    "city": station.city,
                    "state": station.state,
                    "latitude": station.latitude,
                    "longitude": station.longitude,
                }
            )
        plan["stops"] = stops
        return Response(
            {
                "route": {
                    "start": start.__dict__,
                    "finish": finish.__dict__,
                    "distance_miles": round(route_miles, 2),
                    "duration_minutes": round(route.duration_seconds / 60, 1),
                    "geometry": route.geometry,
                },
                "fuel": plan,
                "meta": {
                    "route_cache_hit": cache_hit,
                    "routing_provider": "OSRM",
                    "station_count_considered": len(candidates),
                },
                "assumptions": [
                    "Vehicle starts with a full 50 gallon tank by default; override initial_fuel_gallons when needed.",
                    "Total cost covers fuel purchased along the route; fuel already in the tank has no assigned cost.",
                    "Fuel economy is fixed at 10 MPG.",
                    "Stations are selected within the requested route corridor.",
                    "Station detours are represented as a corridor approximation.",
                ],
            }
        )


def _cached_geocode(query):
    query_key = hashlib.sha256(query.strip().lower().encode("utf-8")).hexdigest()
    cache_key = f"geocode:{query_key}"
    place = cache.get(cache_key)
    if place is None:
        last_request = cache.get("nominatim:last_request")
        if last_request is not None:
            from time import monotonic, sleep

            delay = 1.0 - (monotonic() - last_request)
            if delay > 0:
                sleep(delay)
        place = NominatimProvider().geocode(query)
        from time import monotonic

        cache.set("nominatim:last_request", monotonic(), timeout=10)
        cache.set(cache_key, place, timeout=86400 * 30)
    return place
