# ClearHaul

Route and fuel-stop planning for US road journeys, built with Django and Django REST Framework. ClearHaul combines a driving route with nearby station prices to estimate where to refuel, how much to buy, and what those purchases will cost.

[Live demo](https://spotter-fuel-planner.vercel.app/demo/) · [API documentation](https://spotter-fuel-planner.vercel.app/api/docs/) · [OpenAPI schema](docs/openapi.yaml) · [Postman collection](postman/spotter-fuel-planner.postman_collection.json)

## Try it

Open the live demo and enter:

| Field | Value |
| --- | --- |
| Starting location | Wichita Falls, TX |
| Destination | Dallas, TX |
| Fuel at start | 10 gallons |

Select **Plan route**, then click the orange fuel-stop marker to inspect the purchase. This example returns approximately **140 miles**, a stop in **Bridgeport, TX**, and **4.004 gallons purchased for $11.14** with the bundled data. Routing results can change with the external provider.

The demo includes 65 geocoded price observations representing 53 station locations. Other journeys may have insufficient station coverage.

## Features

- Driving routes rendered with Leaflet and free OpenStreetMap tiles.
- Fuel planning with a 500-mile maximum range, 10 MPG, and configurable starting fuel.
- Station selection based on route proximity, reachable distance, and price.
- Purchase quantities and costs, route GeoJSON, distance, duration, and station details in one API response.
- Cached endpoint lookups and routes; one OSRM request per uncached route.
- CSV import and resumable batch station geocoding, kept outside the request path.
- Request validation and explicit errors for unknown locations, unavailable providers, and infeasible plans.

## Architecture

| Component | Responsibility |
| --- | --- |
| [API view](routing/api/views.py) | Validate requests, reuse cached locations/routes, and return the plan |
| [Provider adapters](routing/services/providers.py) | Nominatim endpoint geocoding and OSRM driving routes |
| [Station repository](routing/services/station_repository.py) | Filter and group stored station observations |
| [Route geometry](routing/services/geometry.py) | Use Shapely to select stations within the route corridor |
| [Fuel planner](routing/services/fuel_planner.py) | Select reachable stations and calculate purchases using Decimal prices |
| [Browser demo](routing/templates/routing/demo.html) | Display the route, stops, and purchase totals |

**Stack:** Python, Django, Django REST Framework, SQLite, HTTPX, Shapely, drf-spectacular, Leaflet, OpenStreetMap, and Vercel. Station coordinates are enriched with the US Census batch geocoder.

## Run locally

Requires Python 3.12+ and internet access for external geocoding and routing services. In PowerShell:

```powershell
git clone https://github.com/Arnavshukla09/Spotter-Fuel-Planner.git
cd Spotter-Fuel-Planner
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py import_fuel_prices fuel-prices-for-be-assessment.csv --clear
.\.venv\Scripts\python.exe manage.py geocode_stations --batch-size 1000
.\.venv\Scripts\python.exe manage.py runserver
```

Open <http://127.0.0.1:8000/demo/> or <http://127.0.0.1:8000/api/docs/>.

The supplied CSV contains 7,531 US observations and 620 non-US rows, which the importer excludes. It has addresses but no coordinates. Geocoding saves progress, so an interrupted run can resume with the same command. Unmatched records can be retried with `--retry-failed`. Coverage depends on the addresses the geocoder can resolve.

## API example

`POST /api/v1/route-plans/`

```json
{
  "start": "Wichita Falls, TX",
  "finish": "Dallas, TX",
  "initial_fuel_gallons": 10,
  "corridor_miles": 10
}
```

Send it locally with PowerShell:

```powershell
$body = @{
    start = "Wichita Falls, TX"
    finish = "Dallas, TX"
    initial_fuel_gallons = 10
    corridor_miles = 10
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/route-plans/" -ContentType "application/json" -Body $body
```

| Field | Default | Accepted values |
| --- | --- | --- |
| `start`, `finish` | Required | US location strings, up to 255 characters |
| `initial_fuel_gallons` | `50` | `0`–`50` gallons |
| `corridor_miles` | `10` | `1`–`50` miles from the route |

The response contains `route`, `fuel`, `meta`, and `assumptions`. Fuel totals include consumption, gallons purchased, purchase cost in USD, and stop details. Metadata reports cache reuse and the number of stations considered.

Errors use HTTP `400` for invalid input, `404` for an unresolved location or missing route, `422` for an infeasible fuel plan, and `503` for unavailable station data or providers.

## Planning assumptions

- The tank holds 50 gallons, with fixed fuel economy of 10 MPG. Starting fuel defaults to a full tank.
- Cost covers fuel purchased during the journey. Fuel already in the tank has no assigned purchase cost; a short journey with a full tank may therefore show $0.
- The planner uses a greedy cheapest-reachable heuristic. It does not guarantee a globally minimum-cost journey.
- Stations are matched through an approximate route corridor. Extra road distance and fuel used to reach a station are not calculated.
- Prices come from the supplied dataset. Where observations share a station ID, city, state, and coordinates, prices are averaged because the source has no timestamp identifying a latest price.
- The deployed station snapshot has limited coverage, and some geocoding matches are approximate. The demo uses historical prices rather than a live price feed.

## Deployment and configuration

Vercel serves Django through [`api/index.py`](api/index.py) and the rewrite in [`vercel.json`](vercel.json). It reads a bundled, read-only SQLite station snapshot. After importing and geocoding locally, refresh that snapshot with:

```powershell
.\.venv\Scripts\python.exe scripts/create_demo_database.py
```

Commit the updated snapshot and redeploy to publish station changes. Run migrations, imports, and geocoding locally; the deployed database is read-only.

| Environment variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Required in production; generate a private random key |
| `DJANGO_DEBUG` | Set to `false` in production; defaults to `true` locally |
| `DJANGO_ALLOWED_HOSTS` | Optional comma-separated hosts for a custom domain; Vercel-assigned hosts are added automatically |
| `ROUTING_BASE_URL` | Optional OSRM-compatible service; defaults to the public OSRM server |
| `GEOCODING_BASE_URL` | Optional Nominatim service; defaults to the public OpenStreetMap instance |
| `EXTERNAL_HTTP_TIMEOUT_SECONDS` | Provider timeout; defaults to `8` |
| `ROUTE_CACHE_TTL_SECONDS` | Route cache lifetime; defaults to `86400` |

Generate a Django secret from the project directory:

```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set variables in the hosting dashboard or your shell. [`.env.example`](.env.example) lists the settings; Django does not automatically load that file. The default providers and map tiles need no API keys. OpenStreetMap tiles use the canonical endpoint and a cross-origin referrer policy.

The current cache is local to each Django process. A larger deployment would need shared caching, coordinated provider rate limits, broader station coverage, and managed or self-hosted routing/geocoding services.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe manage.py check
```

The suite contains 10 tests covering fuel range boundaries, purchase decisions, unreachable stations, partial starting fuel, API validation, route-cache reuse, and the homepage redirect. External providers are mocked in API tests; the suite does not depend on live services.
