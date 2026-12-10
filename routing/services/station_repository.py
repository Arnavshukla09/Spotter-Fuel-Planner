from math import cos, radians
from types import SimpleNamespace

from django.db.models import Avg, Count, Min

from routing.models import FuelStation
from routing.services.geometry import stations_near_route


def route_station_observations(geometry, route_miles: float, corridor_miles: float):
    """Return nearby physical stations with an average of source price observations."""
    queryset = FuelStation.objects.filter(latitude__isnull=False, longitude__isnull=False)
    coordinates = geometry["coordinates"]
    mean_latitude = sum(point[1] for point in coordinates) / len(coordinates)
    margin_latitude = corridor_miles / 69.0
    margin_longitude = corridor_miles / max(69.0 * abs(cos(radians(mean_latitude))), 1.0)
    queryset = queryset.filter(
        latitude__range=(
            min(point[1] for point in coordinates) - margin_latitude,
            max(point[1] for point in coordinates) + margin_latitude,
        ),
        longitude__range=(
            min(point[0] for point in coordinates) - margin_longitude,
            max(point[0] for point in coordinates) + margin_longitude,
        ),
    )
    groups = queryset.values("source_station_id", "city", "state", "latitude", "longitude").annotate(
        name=Min("name"),
        address=Min("address"),
        rack_id=Min("rack_id"),
        price_per_gallon=Avg("price_per_gallon"),
        observation_count=Count("id"),
    )
    stations = [SimpleNamespace(**group) for group in groups]
    return stations_near_route(geometry, stations, route_miles, corridor_miles)
