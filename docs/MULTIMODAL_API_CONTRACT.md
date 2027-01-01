# RouteWise multimodal journey API contract

## Current implemented endpoint

`POST /api/transit/metro/plan` accepts the existing origin/destination coordinates and optional strategy controls. Existing road endpoints (`/api/road-routes/calculate`, `/api/road-routes/compare`, and `/api/road-routes/geometry`) remain unchanged.

### Request

```json
{
  "origin": {"name": "Connaught Place", "latitude": 28.6315, "longitude": 77.2167},
  "destination": {"name": "Karol Bagh", "latitude": 28.6514, "longitude": 77.1907},
  "strategy": "fastest",
  "alternatives": 4
}
```

Strategies:
- `fastest`: minimum estimated elapsed duration.
- `fewest_transfers`: lexicographically minimize transfer count, then duration.
- `balanced`: generalized-time objective using a 1.2 walking-time multiplier and a 240-second interchange penalty.
- `cheapest`: reserved but rejected with HTTP 422 until verified fare data exists.

`alternatives` is bounded to 1–5.

### Response shape

The response includes:
- `status`, `service_date`, `active_service_ids`, `strategy`
- `alternatives[]`: distinct candidate station-pair itineraries
- `recommended_alternative_id`
- `candidate_counts`: candidate counts and evaluated pair count
- `capabilities`: pedestrian network, verified fares, timetable and live-departure flags
- `data_quality`: explicit provenance and limitations

Each alternative includes origin/destination station, access/egress distance and estimated time, total duration, metro distance, transfer-walk distance, transfer count, walking distance, legs, candidate pair and optimization explanation.

Each leg contains mode, from/to GTFS stops, line, route ID, colour, agency, shape ID, geometry, distance, duration, transfer flag and geometry quality.

### Trust semantics

- Access and egress currently use straight-line distance divided by a walking-speed assumption. They are not pedestrian routes.
- GTFS transfer edges use `transfers.txt` when available. Geometry is a station-coordinate connector, not a verified indoor path.
- Metro travel time is distance-based, not a published timetable prediction.
- No live departure/disruption data or verified fare source is configured.
- Cheapest is rejected rather than assigning invented prices.
- Road traffic scenarios remain simulated and apply to the road engine only.
- No station entrance, sidewalk, crossing or step-free accessibility claim is made.

## Unified graph architecture

`backend/app/multimodal_router.py` defines `MobilityNode`, `MobilityEdge`, `MobilityGraph` and `MultimodalRouter`. It currently adapts GTFS metro platforms, line edges and explicit interchange edges into a mode-neutral graph. The C++ road engine remains the source of road routing and its existing API is preserved. A pedestrian graph provider is an extension point, not yet a configured data source.

## Future timetable contract

A schedule-aware provider must validate GTFS service dates, calendar exceptions, timezone, stop-time completeness, frequencies and transfer feasibility before emitting scheduled departures/arrivals. The current response deliberately reports `schedule_used: false`.

## Error responses

- 422: invalid strategy, unavailable fare objective, no active service or no connected candidate pair.
- 503: metro feed or unified router not configured.
- 422/400 request validation: invalid coordinate fields or alternative count.

Never infer missing data. Return explicit unavailable capabilities and source-quality warnings.
