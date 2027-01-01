# RouteWise unified multimodal routing

## Graph model

`backend/app/multimodal_router.py` introduces a mode-neutral directed graph:

- `MobilityNode`: stable ID, mode, WGS84 coordinate, label and source attributes.
- `MobilityEdge`: source/target, mode, duration, distance, route ID, optional geometry and transfer metadata.
- `MobilityGraph`: validates endpoints and non-negative edge costs; future bus, rail, cycling and walking providers can add nodes/edges without changing the path interface.
- `MultimodalRouter`: adapts GTFS metro platforms and directed connections into the graph and evaluates multiple access/egress station pairs.

The existing C++ road graph remains the authoritative road-routing engine. This milestone does not duplicate its road edges into Python or pretend that road routes are pedestrian routes. A future adapter can expose a pedestrian graph using the same node/edge contract.

## Candidate station selection

For each endpoint, the router considers up to eight nearby GTFS platforms within a 2 km geodesic access radius. It evaluates the Cartesian product of origin and destination candidates, discards disconnected pairs and ranks complete journeys. This avoids the previous nearest-station-only failure mode.

Access and egress are currently straight-line distance estimates converted to walking time using 1.25 m/s. They are not routed paths. GTFS station coordinates are not assumed to be station entrance coordinates. No crossing, sidewalk, accessibility or entrance claim is made.

## Optimization

Supported strategies:

- `fastest`: estimated duration.
- `fewest_transfers`: lexicographic minimum transfer count, then duration.
- `balanced`: estimated duration plus a four-minute interchange penalty and a walking-time preference term.

The generalized-time weights are preference assumptions, not learned parameters or measured traveller utility. They are returned in the response so the client can explain the ranking.

`cheapest` is explicitly rejected until verified fare data is configured. It is preferable to report unavailable than to fabricate fares or rank by an invented cost.

## Alternatives

Up to five distinct candidate station-pair journeys are returned. Each contains leg geometry, line identity, transfer flags, walking totals, optimization metadata and data-quality flags. Distinct station pairs are retained as meaningful alternatives rather than presenting cosmetic variations of the same path.

## Pedestrian and interchange data

GTFS `transfers.txt` provides explicit platform transfer edges and minimum transfer times where available. Those edges are represented as interchange walks, but their geometry is only a station-coordinate connector unless the feed provides better geometry. Access/egress are explicitly labelled as unrouted estimates.

When a pedestrian network is configured, inject it into `MultimodalRouter(pedestrian_network=...)` and add verified entrance connectors. Do not infer entrances from station centroids. A suitable source should preserve OSM footway/path/access restrictions and crossing attributes.

## Timetables, fares and traffic

The existing GTFS loader reads service calendars and calendar-date exceptions. It does not use stop-time departures to produce a scheduled itinerary. Travel time is distance-based. No live departure or disruption feed is integrated. No verified fare source is present. Road traffic scenarios remain simulated and belong to the existing C++ road graph; they are not silently applied to metro legs.

The graph and API are ready for a schedule-aware edge provider, but schedule routing must be implemented only after validating feed provenance, timezone, service dates, stop-time completeness, frequency rules, and transfer feasibility.

## API

`POST /api/transit/metro/plan` accepts:
```json
{
  "origin": {"name": "A", "latitude": 28.6, "longitude": 77.2},
  "destination": {"name": "B", "latitude": 28.62, "longitude": 77.22},
  "strategy": "fastest",
  "alternatives": 4
}
```

Strategies: `fastest`, `fewest_transfers`, `balanced`, `cheapest`. Cheapest returns HTTP 422 until verified fare data is available. Alternatives are bounded from 1 to 5. Response includes `alternatives`, `recommended_alternative_id`, `candidate_counts`, `capabilities`, and `data_quality`.

## Validation

Run:
```powershell
cd backend
python -m unittest discover -s tests -v
```

The synthetic tests validate graph construction, candidate pair enumeration, alternative station pairs and honest fare capability rejection. Validate against the local GTFS ZIP and NCR road graph before treating the integration as production-ready.
