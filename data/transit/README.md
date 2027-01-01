# Delhi NCR transit data

This directory is reserved for validated public-transport datasets used by RouteWise.

## Required inputs

Prefer official or licensed GTFS/GTFS-Realtime feeds where available. A static station/line graph can support indicative interchange planning but cannot establish live departures, service disruptions, exact platform assignments, or reliable door-to-door ETAs.

Expected normalized tables:
- `stops`: stop_id, name, latitude, longitude, parent_station, accessibility flags
- `routes`: route_id, agency_id, short_name, long_name, mode
- `trips`: trip_id, route_id, service_id, headsign
- `stop_times`: trip_id, stop_id, stop_sequence, arrival_time, departure_time
- `calendar` / `calendar_dates`: service availability
- `transfers`: from_stop_id, to_stop_id, min_transfer_seconds, transfer_type
- `fare_rules` / `fare_attributes`: only where an authoritative source exists

## Data governance

- Record source URL, licence, retrieval timestamp, and dataset version.
- Validate coordinate bounds, duplicate IDs, orphan references, and service calendars.
- Never fabricate station exits, fares, schedules, or accessibility features.
- Do not commit large raw GTFS archives or proprietary datasets. Store a reproducible acquisition/normalization script and document local paths.
- Do not publish user location history.
