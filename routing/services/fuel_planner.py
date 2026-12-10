from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


class NoFeasiblePlan(ValueError):
    pass


@dataclass(frozen=True)
class StationCandidate:
    station: object
    route_miles: float


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def plan_fuel_stops(
    candidates: list[StationCandidate],
    route_miles: float,
    *,
    mpg: float = 10.0,
    max_range_miles: float = 500.0,
    initial_fuel_gallons: float = 50.0,
) -> dict:
    if mpg <= 0 or max_range_miles <= 0 or route_miles < 0:
        raise ValueError("mpg and max_range_miles must be positive and route_miles cannot be negative")
    tank_capacity = max_range_miles / mpg
    if not 0 <= initial_fuel_gallons <= tank_capacity:
        raise ValueError("initial_fuel_gallons must fit within the vehicle's tank capacity")
    if route_miles == 0 or route_miles <= initial_fuel_gallons * mpg:
        return _result(route_miles, mpg, max_range_miles, [], Decimal("0"))

    stations = sorted(
        (candidate for candidate in candidates if 0 < candidate.route_miles < route_miles),
        key=lambda candidate: candidate.route_miles,
    )
    if not stations or stations[0].route_miles > initial_fuel_gallons * mpg + 1e-9:
        raise NoFeasiblePlan("No fuel station is reachable from the starting fuel level")

    fuel = initial_fuel_gallons
    position = 0.0
    stops = []
    total_cost = Decimal("0")

    while route_miles - position > fuel * mpg + 1e-9:
        reachable = [
            candidate for candidate in stations if position < candidate.route_miles <= position + fuel * mpg + 1e-9
        ]
        if not reachable:
            raise NoFeasiblePlan("No station sequence satisfies the 500 mile range")

        chosen = min(reachable, key=lambda candidate: (candidate.station.price_per_gallon, candidate.route_miles))
        fuel -= (chosen.route_miles - position) / mpg
        price = Decimal(str(chosen.station.price_per_gallon))
        cheaper_ahead = [
            candidate
            for candidate in stations
            if chosen.route_miles < candidate.route_miles <= chosen.route_miles + max_range_miles + 1e-9
            and candidate.station.price_per_gallon < price
        ]
        if cheaper_ahead:
            target = min(cheaper_ahead, key=lambda candidate: candidate.route_miles)
            purchase = max(0.0, (target.route_miles - chosen.route_miles) / mpg - fuel)
        else:
            purchase = max(
                0.0,
                min(tank_capacity - fuel, (route_miles - chosen.route_miles) / mpg - fuel),
            )

        if purchase <= 1e-9:
            position = chosen.route_miles
            continue

        cost = _money(price * Decimal(str(purchase)))
        total_cost += cost
        fuel += purchase
        stops.append(
            {
                "station": chosen.station,
                "route_miles": round(chosen.route_miles, 2),
                "gallons": round(purchase, 3),
                "price_per_gallon": price,
                "cost": cost,
            }
        )
        position = chosen.route_miles

    if route_miles - position > fuel * mpg + 1e-6:
        raise NoFeasiblePlan("The final station cannot reach the destination")
    return _result(route_miles, mpg, max_range_miles, stops, total_cost)


def _result(route_miles, mpg, max_range_miles, stops, total_cost):
    gallons = sum(item["gallons"] for item in stops)
    return {
        "mpg": mpg,
        "max_range_miles": max_range_miles,
        "total_consumption_gallons": round(route_miles / mpg, 3),
        "gallons_purchased": round(gallons, 3),
        "total_cost_usd": str(total_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "stops": stops,
    }
