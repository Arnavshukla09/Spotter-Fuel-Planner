# ClearHaul: Project scope

ClearHaul is a Django backend assessment project with a browser demo. It accepts US start and finish locations and returns a driving route, suggested refuelling stops, purchase quantities, and estimated fuel spend.

## Requirements

- Use Django and Django REST Framework.
- Use the supplied station-price CSV.
- Assume 10 MPG and a maximum vehicle range of 500 miles.
- Request one driving route per uncached journey.
- Return a route and fuel-stop information that can be inspected in Postman or on a map.

## Implementation decisions

- Station addresses are enriched with coordinates in a resumable Census batch command before route requests.
- Endpoint geocoding and route lookups are cached separately.
- Starting fuel defaults to a full 50-gallon tank and can be overridden.
- Stations are filtered through a configurable route corridor, then evaluated by a greedy price-based heuristic.
- Conflicting price observations are preserved and averaged for matching station locations; the source has no observation timestamps.
- The browser demo uses Leaflet and free OpenStreetMap tiles.

## Demo boundaries

The Vercel deployment reads a fixed SQLite snapshot with limited station coverage. Prices are historical, some geocoding matches are approximate, and station detour distance is not routed separately. The estimate covers fuel purchased during the journey.

See the [README](README.md) for the live demo, API, setup, and deployment instructions.
