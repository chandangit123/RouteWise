# RouteWise Multimodal Journey API Contract

This document defines the target contract for the multimodal journey planner. It is not a claim that transit routing is already implemented.

## POST /api/journeys/plan

### Request

```json
{
  "origin": {"name": "Connaught Place", "latitude": 28.6315, "longitude": 77.2167},
  "destination": {"name": "Cyber Hub", "latitude": 28.4946, "longitude": 77.0888},
  "departure_time": "2027-01-01T20:30:00+05:30",
  "objectives": ["fastest", "cheapest", "least_walking"],
  "preferences": {
    "max_walking_km": 2.0,
    "max_transfers": 3,
    "accessible_only": false,
    "modes": ["walk", "metro", "bus", "auto", "taxi"]
  }
}
```

### Response

```json
{
  "journey_id": "opaque-id",
  "status": "partial",
  "recommended_route_id": "route-fastest",
  "alternatives": [
    {
      "route_id": "route-fastest",
      "objective": "fastest",
      "label": "Fastest",
      "summary": {
        "duration_seconds": 3300,
        "distance_meters": 12500,
        "fare_inr": {"amount": 85, "is_estimate": true},
        "walking_meters": 650,
        "transfer_count": 1
      },
      "legs": [
        {
          "leg_id": "leg-1",
          "mode": "walk",
          "from": {"name": "Origin", "latitude": 0, "longitude": 0},
          "to": {"name": "Metro station", "latitude": 0, "longitude": 0},
          "duration_seconds": 420,
          "distance_meters": 480,
          "fare_inr": {"amount": 0, "is_estimate": false},
          "instructions": ["Walk to the station entrance"],
          "geometry": [],
          "provider": "configured-provider",
          "confidence": "high"
        }
      ],
      "warnings": []
    }
  ],
  "data_sources": [
    {"name": "OpenStreetMap", "kind": "road_network", "freshness": "dataset timestamp"}
  ],
  "limitations": ["Transit provider not configured"]
}
```

The example coordinates and values above are schema illustrations only, not a real itinerary.

## Leg modes

Allowed values: `walk`, `metro`, `bus`, `auto`, `taxi`, `car`, `rail`, `unknown`.

Transit-specific optional fields:
- `line_id`, `line_name`, `route_short_name`
- `board_stop`, `alight_stop`, `stop_count`
- `headsign`, `departure_time`, `arrival_time`
- `platform`, `station_exit` (only if source data supplies them)
- `transfer_walk_meters`

## Status and trust semantics

- `complete`: all legs were planned using configured sources.
- `partial`: one or more legs are estimates or a provider is unavailable.
- `unavailable`: no safe, supported route can be returned.
- `simulated`: traffic multiplier is a simulation, not a live feed.
- `is_estimate`: fare is not confirmed by an authoritative fare source.
- Missing data must be null/omitted, never guessed.
- The API returns provider/source metadata and warnings with each route.

## Optimization semantics

- Fastest minimizes elapsed seconds, including transfer and waiting penalties.
- Cheapest minimizes estimated fare in INR; unknown fares cannot silently become zero.
- Shortest minimizes total metres across all leg types.
- Least walking minimizes walking metres, subject to configured journey time and transfer constraints.
- Fewest transfers minimizes interchange count.
- Balanced uses normalized weighted factors and returns its scoring explanation.

## Error responses

Use standard FastAPI HTTP errors with actionable detail:
- 400 invalid coordinates/preferences
- 404 no supported journey
- 422 invalid request schema
- 429 provider rate limit
- 502 upstream provider unavailable
- 503 network/provider not configured

## Road API compatibility

Existing `/api/road-routes/*` endpoints remain available while the journey planner is introduced. Road results must retain their current response fields until the frontend migration is complete.
