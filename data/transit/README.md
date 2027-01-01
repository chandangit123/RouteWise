# Delhi Metro GTFS input

Place a validated, licensed static GTFS ZIP at `data/transit/delhi_metro_gtfs.zip`.

Required files: `stops.txt`, `routes.txt`, `trips.txt`, and `stop_times.txt`. Optional: `transfers.txt`, service calendars, and fare tables.

## Data provenance

Use a current feed published by DMRC or another authorized transport-data provider. Record its source URL, licence/terms, retrieval date, and service period before use. Do not scrape private endpoints or commit a feed unless redistribution is permitted. The raw ZIP is intentionally not committed.

## Current implementation limits

- Static stop sequence creates metro station connectivity.
- Stop-to-stop time is an indicative distance/speed estimate, not a timetable prediction.
- The planner does not yet calculate departure-time-aware service, headways, live disruptions, exact platforms, station exits, or official fares.
- GTFS transfer records are used only when supplied.
- First/last-mile station access is straight-line distance, not a pedestrian route.
- Check feed service dates and provenance before relying on results.

API: `/api/transit/metro/status`, `/api/transit/metro/stations/nearby`, and `/api/transit/metro/plan`. Without a configured feed, endpoints report unavailability rather than inventing routes.

## Next milestones

1. Obtain and validate an authorized DMRC GTFS feed.
2. Add service-calendar validation and expiry warnings.
3. Add a pedestrian graph for station access and interchange walks.
4. Implement timetable-aware earliest-arrival routing.
5. Add official fare rules and source metadata.
6. Move unified multimodal graph search into the C++ routing engine.
