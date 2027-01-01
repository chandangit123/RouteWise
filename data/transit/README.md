# Delhi NCR Metro GTFS input

Place a validated, licensed static GTFS ZIP at `data/transit/delhi_metro_gtfs.zip`.

Required files: `stops.txt`, `routes.txt`, `trips.txt`, and `stop_times.txt`. Optional files used when present: `transfers.txt`, `calendar.txt`, and `shapes.txt`.

## Data provenance

Use a current feed published by DMRC or another authorized transport-data provider. Record its source URL, licence/terms, retrieval date, and service period before use. Do not scrape private endpoints or commit a feed unless redistribution is permitted. The raw ZIP is intentionally not committed.

## Current implementation

- Builds station-to-station connectivity from GTFS trip stop sequences.
- Uses explicit GTFS transfer records; transfer type 3 (not possible) is excluded.
- Uses GTFS shape points to provide approximate map geometry for each station-to-station segment.
- Exposes service-calendar coverage and whether a calendar period includes the server's current date.
- Estimates in-vehicle duration from geographic station distance and a fixed average speed.
- Estimates access and egress by straight-line distance; these are not pedestrian directions.

## Important limitations

- This is not timetable-aware earliest-arrival routing. Stop-time departure and arrival values are not used to calculate a particular departure.
- Calendar exceptions in `calendar_dates.txt` are not yet applied to active service-day checks.
- Shape segment geometry is selected by nearest shape points to station coordinates. It is indicative and should be visually checked against the map.
- Interchange instructions use GTFS transfer records; exact platforms, station exits and indoor pedestrian paths are not provided.
- No live departures, disruptions, official fares or real-time service status are provided.
- Check feed service dates, provenance and licence before relying on results.

API: `/api/transit/metro/status`, `/api/transit/metro/stations/nearby`, and `/api/transit/metro/plan`. Without a configured feed, endpoints report unavailability rather than inventing routes.

## Next milestones

1. Validate feed provenance and calendar exceptions.
2. Verify shape geometry and transfer behavior against selected known journeys.
3. Add a pedestrian graph for station access and interchange walks.
4. Implement timetable-aware earliest-arrival routing.
5. Add official fare rules and source metadata.
6. Move unified multimodal graph search into the C++ routing engine.
