from math import cos, hypot, radians

from shapely.geometry import LineString, Point

from .fuel_planner import StationCandidate


def stations_near_route(route_geometry: dict, stations, route_miles: float, corridor_miles: float = 10.0):
    coordinates = route_geometry["coordinates"]
    mean_latitude = sum(point[1] for point in coordinates) / len(coordinates)
    longitude_scale = 69.0 * cos(radians(mean_latitude))
    projected = [(point[0] * longitude_scale, point[1] * 69.0) for point in coordinates]
    line = LineString(projected)
    length = line.length or 1.0
    if hasattr(stations, "filter"):
        margin_latitude = corridor_miles / 69.0
        margin_longitude = corridor_miles / max(longitude_scale, 1.0)
        stations = stations.filter(
            latitude__range=(
                min(point[1] for point in coordinates) - margin_latitude,
                max(point[1] for point in coordinates) + margin_latitude,
            ),
            longitude__range=(
                min(point[0] for point in coordinates) - margin_longitude,
                max(point[0] for point in coordinates) + margin_longitude,
            ),
        )
    results = []
    for station in stations:
        if station.longitude is None or station.latitude is None:
            continue
        point = Point(station.longitude * longitude_scale, station.latitude * 69.0)
        offset = line.project(point)
        nearest = line.interpolate(offset)
        distance_miles = hypot(point.x - nearest.x, point.y - nearest.y)
        if distance_miles <= corridor_miles:
            results.append(StationCandidate(station, route_miles * offset / length))
    return results
