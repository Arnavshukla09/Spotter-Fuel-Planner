# Spotter Fuel Planner

A Django REST API that accepts US start and finish locations, requests one driving route, finds local fuel stations near that route, and returns a range-safe, cost-aware refuelling plan.

## Quick start

Requires Python 3.12 or newer. In PowerShell:

```powershell
git clone https://github.com/Arnavshukla09/Spotter-Fuel-Planner.git
cd Spotter-Fuel-Planner
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock.txt
python manage.py migrate
python manage.py import_fuel_prices fuel-prices-for-be-assessment.csv --clear
python manage.py geocode_stations --batch-size 1000
python manage.py runserver
```

The API is available at `POST http://127.0.0.1:8000/api/v1/route-plans/`. OpenAPI documentation is at `http://127.0.0.1:8000/api/docs/`, and the minimal visual demo is at `http://127.0.0.1:8000/demo/`.

The Vercel setup uses the WSGI entry point declared in `pyproject.toml` and the function bundle configuration in `vercel.json`. After importing and geocoding stations locally, create a clean, read-only station snapshot with `python scripts/create_demo_database.py`; it writes `deployment-data/fuel-stations.sqlite3`, which is included in the deployment bundle. Vercel's function reads this fixed snapshot; import, migration, and geocoding commands should be run locally rather than against its read-only runtime. Add `DJANGO_SECRET_KEY` as a Vercel environment variable with a newly generated secret and set `DJANGO_DEBUG=false`. Vercel's assigned deployment hostnames are added to Django's allowed hosts automatically. API route and geocoding cache entries are instance-local, and station price updates require a new deployment. The checked-in assessment data does not include station coordinates; route plans that require stops need nearby stations successfully geocoded.

The CSV has no coordinates. Before requesting a route, enrich imported US stations with the one-time, resumable Census geocoder command:

```powershell
python manage.py geocode_stations --batch-size 1000
```

The command processes all pending observations in batches and resumes from saved progress when rerun after an interruption. No-match records are marked attempted and won't loop on each run; use `python manage.py geocode_stations --retry-failed --batch-size 1000` when retrying those. This keeps geocoding out of the request path. The command pauses briefly between batches; use a production geocoder or a prepared coordinate file for a high-volume deployment. Setup and route requests require internet access to the external providers.

## Request

```http
POST /api/v1/route-plans/
Content-Type: application/json
```

```json
{
  "start": "Knoxville, TN",
  "finish": "Nashville, TN",
  "initial_fuel_gallons": 50,
  "corridor_miles": 10
}
```

`initial_fuel_gallons` defaults to a full 50-gallon tank. The fixed assessment assumptions are 10 MPG and a 500-mile maximum range. `corridor_miles` controls how far a station may be from the returned route; the default is 10 miles. The reported cost includes purchases made along the route; the starting fuel has no assigned purchase cost.

The response includes the route as GeoJSON, distance and duration, fuel consumption, total purchased gallons, total cost, selected station details, assumptions, and a route-cache indicator. The route geometry can be rendered directly with Leaflet or MapLibre.

## Design decisions

- OSRM is the default routing adapter and receives one request for an uncached route. Use a compatible managed or self-hosted OSRM adapter for production reliability. Other routing services require a compatible adapter.
- Nominatim geocodes only the two endpoint locations and caches them. It is not used to geocode the station dataset.
- The Census geocoder enriches station coordinates once and stores them locally.
- Endpoint geocoding accepts US mainland, Alaska, and Hawaii locations. Island or remote routes without nearby fuel observations may still return `422`.
- Canadian rows are filtered out during import. The source contains 7,531 US observations and 620 non-US rows.
- Duplicate observations are preserved because the source has no timestamp and conflicting prices cannot be called “latest” honestly. For route planning, observations sharing the same source station ID, city, state, and coordinates are grouped and their prices averaged; the returned stop price reflects that deterministic policy.
- Fuel planning uses Decimal prices and a greedy cheapest-reachable rule. It never chooses a leg longer than 500 miles and returns `422` when the cached station set cannot complete the route.
- Station detours are represented by a route corridor, not an additional routing call, which keeps the request within the assessment’s one-call target.

## Verification

```powershell
python -m pytest -q
python -m ruff check .
python manage.py check
```

External providers are adapter modules and should be mocked in API tests. The local test suite never depends on live geocoding or routing services.

## Assessment demonstration

Import `postman/spotter-fuel-planner.postman_collection.json` and start the server. Open `/demo/` for a visual route and fuel-stop map or send the same request in Postman. For the Loom, show the request, the route and fuel stops, then briefly walk through `routing/services/fuel_planner.py`, the provider adapters, and the import/geocoding commands.
