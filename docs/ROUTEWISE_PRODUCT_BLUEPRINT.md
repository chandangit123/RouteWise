# RouteWise — Product and Engineering Blueprint

## Product promise

RouteWise helps a traveller understand the complete journey from a real origin to a real destination. It must answer:
- What are the practical ways to get there?
- How long, how far, and how much will each option take/cost?
- Which metro/bus services and interchanges are involved?
- How do I complete the first and last mile?
- Why is one route recommended over another?
- What changes when road traffic conditions change?

The first launch geography is Delhi NCR. The architecture must support other cities without hard-coded city logic.

## Product principles

1. Clarity before density: show a useful recommendation first, then progressively disclose detail.
2. Never fabricate transport services, fares, station exits, live status, or ETAs. Every estimate has a source and confidence label.
3. Separate road routing from transit routing. A road-only Dijkstra result must never be presented as a metro/bus itinerary.
4. Mobile-first: the primary journey flow must work with one hand, large touch targets, and a map that does not hide directions.
5. Human product design: restrained typography, deliberate spacing, consistent iconography, meaningful empty/loading/error states, no gratuitous gradients or AI-style decorative cards.
6. Explain trade-offs: fastest, cheapest, least walking, fewest transfers, and balanced.

## Core user journey

1. Enter origin and destination using geocoding suggestions or current location.
2. Choose departure time (default: leave now) and travel preferences (optional).
3. Request journey alternatives.
4. Review a recommended route and alternatives.
5. Open a route to see a map and ordered leg-by-leg instructions.
6. Follow the first/last-mile instructions and interchange guidance.
7. If traffic changes, recalculate affected road legs and clearly show what changed.

## Route types

- Walk only
- Metro + walk
- Bus + walk
- Metro + auto/cab
- Bus + metro
- Road vehicle (car/taxi)
- Auto/rickshaw + transit combinations where supported

Each itinerary is a sequence of typed legs. A leg contains mode, origin, destination, distance, duration, estimated fare, geometry, instructions, source, and confidence. Transit legs additionally contain route/line, boarding stop, alighting stop, stop count, and transfer metadata where available.

## Recommendation objectives

- Fastest: minimize total elapsed time, including walking and transfer penalties.
- Cheapest: minimize total estimated fare, with fare provenance and an explicit estimate label.
- Shortest: minimize total journey distance, not just road distance.
- Least walking: minimize walking distance while respecting a reasonable time ceiling.
- Fewest transfers: minimize interchange count, with duration as a tie-breaker.
- Balanced: weighted score across time, cost, walking, and transfers. Expose the factors rather than hiding them.

## Architecture

### Frontend
- React + Vite + TypeScript (migrate existing JavaScript incrementally)
- Leaflet / React-Leaflet with OpenStreetMap tiles and attribution
- Responsive planner, route comparison, journey details, and map overlays
- API client with typed request/response models and loading/error handling

### Backend
- FastAPI as the API and orchestration layer
- C++17 Dijkstra engine remains the road-network optimization engine
- pybind11 exposes the native graph engine to Python
- Separate providers/adapters for geocoding, road routing, transit data, and fare estimates
- PostgreSQL/PostGIS for persisted network/transit data when needed
- Redis for cache and rate-limit coordination when the app grows

### Routing
- Road graph: OSM-derived directed edges with distance, road class, speed assumptions, and traffic multiplier.
- Transit graph: stations/stops and scheduled or frequency-based service edges, including transfer and access/egress walking edges.
- Multimodal graph: connect pedestrian access nodes, transit stops, and road pickup/drop-off points. Use a generalized cost function with explicit units/weights.
- Run separate Dijkstra searches for distance, time, and fare objectives, or a multi-criteria label-setting approach when Pareto alternatives are required.
- Do not mix INR, minutes, and kilometres without normalization or a documented generalized-cost model.

## Data and trust

- OpenStreetMap provides road geometry and many pedestrian/road features; it does not by itself provide a complete, authoritative metro/bus timetable or live service status.
- Transit routing requires a reliable source such as official GTFS/GTFS-Realtime feeds or a curated, validated station/line dataset. If only a static station graph is available, label results as indicative.
- Public Nominatim usage must respect its usage policy, request rate, caching, and identification requirements. Production autocomplete should use a compliant provider or self-hosted service.
- Simulated traffic is always labelled simulated. It must not be called live traffic.
- Fare outputs are labelled estimates unless verified against an official fare source.
- Every route response should expose data freshness, provider, and confidence metadata.

## API direction

- GET /api/health
- GET /api/places/search?q=...
- POST /api/journeys/plan
- GET /api/journeys/{journey_id}
- POST /api/journeys/{journey_id}/recalculate
- GET /api/transit/stations/nearby?lat=...&lon=...
- GET /api/network/status

A journey plan request includes origin, destination, departure_time, preferences, and requested objectives. A response includes alternatives, recommendation_reason, itinerary legs, summary metrics, map geometry, data_sources, freshness, and warnings.

## UI information hierarchy

### Desktop
- Compact top navigation and branded map-first workspace.
- Search/planner panel on the left, map on the right.
- Route alternatives below the search summary.
- Selected journey detail in an expandable itinerary panel.

### Mobile
- Search fields at the top.
- Results as a bottom sheet / stacked cards.
- Map remains accessible and can expand full-screen.
- Each itinerary leg is a readable vertical timeline.
- Sticky action to switch between directions and map.

### Visual direction
- Editorial, transport-native visual language.
- Warm off-white canvas, ink/navy text, one confident green accent, restrained secondary colors.
- Typography with clear hierarchy; avoid excessive pill badges, gradients, glassmorphism, and oversized empty hero sections.
- Accessible contrast, keyboard navigation, visible focus, reduced-motion support, and 44px minimum touch targets.

## Delivery sequence

1. Stabilize the existing road-routing baseline and API contracts.
2. Rework the responsive planner shell and map/directions layout without breaking existing road route functionality.
3. Add a typed journey response model and itinerary timeline.
4. Add nearby metro/station discovery and a verified Delhi Metro graph.
5. Implement multimodal route composition with explicit walking and transfer legs.
6. Add fare/time estimates with source and confidence labels.
7. Improve traffic simulation, road-segment visualization, and route recalculation.
8. Add automated tests, data validation, accessibility checks, and deployment documentation.

## Acceptance criteria

- A user can search and select real origin/destination places on desktop and mobile.
- Invalid, same, unsupported, or out-of-network locations receive clear explanations.
- Road routes are calculated by the C++ engine and their geometry matches the returned path.
- Transit legs are returned only when backed by a configured transit dataset/provider.
- Each alternative displays total time, distance, fare estimate, walking distance, and transfers when known.
- Itinerary instructions are ordered and actionable.
- Simulated traffic is visibly labelled and recalculation updates the affected route.
- Map and itinerary remain usable at 320px viewport width.
- Tests cover route objectives, snapping, disconnected networks, traffic changes, transit transfers, and missing data.
