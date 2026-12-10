from decimal import Decimal
from types import SimpleNamespace

import pytest

from routing.services.fuel_planner import NoFeasiblePlan, StationCandidate, plan_fuel_stops


def station(name, price):
    return SimpleNamespace(
        source_station_id=name,
        name=name,
        address="x",
        city="x",
        state="TX",
        latitude=1.0,
        longitude=1.0,
        price_per_gallon=Decimal(str(price)),
    )


def test_full_tank_short_route_needs_no_stop():
    result = plan_fuel_stops([], 300)
    assert result["stops"] == []
    assert result["total_consumption_gallons"] == 30


def test_long_route_prefers_cheaper_reachable_station():
    candidates = [StationCandidate(station("A", 4), 400), StationCandidate(station("B", 3), 700)]
    result = plan_fuel_stops(candidates, 900)
    assert [stop["station"].name for stop in result["stops"]] == ["A", "B"]
    assert result["total_cost_usd"] == "140.00"


def test_route_without_reachable_station_fails():
    with pytest.raises(NoFeasiblePlan):
        plan_fuel_stops([StationCandidate(station("A", 3), 600)], 900)


def test_uses_lower_price_ahead_without_exceeding_tank_range():
    candidates = [StationCandidate(station("A", 4), 400), StationCandidate(station("B", 3), 700)]
    result = plan_fuel_stops(candidates, 900)
    assert [(stop["station"].name, stop["gallons"]) for stop in result["stops"]] == [
        ("A", 20.0),
        ("B", 20.0),
    ]
    assert result["total_cost_usd"] == "140.00"


def test_rejects_initial_fuel_above_tank_capacity():
    with pytest.raises(ValueError):
        plan_fuel_stops([], 100, initial_fuel_gallons=51)


def test_partial_starting_fuel_can_reach_a_nearby_station():
    candidates = [StationCandidate(station("A", 3), 100), StationCandidate(station("B", 4), 500)]
    result = plan_fuel_stops(candidates, 600, initial_fuel_gallons=10)
    assert [stop["station"].name for stop in result["stops"]] == ["A"]
    assert result["stops"][0]["gallons"] == 50.0
    assert result["total_cost_usd"] == "150.00"


def test_destination_at_exact_range_needs_no_additional_fuel():
    result = plan_fuel_stops([], 500)
    assert result["gallons_purchased"] == 0
    assert result["total_cost_usd"] == "0.00"
