"""GTFS-backed Delhi NCR metro network with indicative routing.

GTFS stop sequences and shapes are used for route topology and map geometry.
Travel times remain estimates until timetable-aware routing is implemented.
"""
from __future__ import annotations

import csv
import io
import math
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

EARTH_RADIUS_M = 6_371_008.8
DEFAULT_METRO_SPEED_KMPH = 32.0
DEFAULT_TRANSFER_SECONDS = 300
MAX_ACCESS_WALK_METERS = 2_000


def _distance_m(a: dict[str, Any], b: dict[str, Any]) -> float:
    lat1, lon1 = math.radians(a["latitude"]), math.radians(a["longitude"])
    lat2, lon2 = math.radians(b["latitude"]), math.radians(b["longitude"])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, h)))


def _read_csv(archive: zipfile.ZipFile, filename: str) -> list[dict[str, str]]:
    try:
        raw = archive.read(filename)
    except KeyError:
        return []
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def _gtfs_date(value: str) -> date | None:
    try:
        return datetime.strptime(value, "%Y%m%d").date()
    except (TypeError, ValueError):
        return None


class MetroNetwork:
    """Loads GTFS stations, route shapes, service calendar and transfers."""

    def __init__(self, feed_path: Path):
        self.feed_path = Path(feed_path)
        self.stops: dict[str, dict[str, Any]] = {}
        self.routes: dict[str, dict[str, Any]] = {}
        self.adjacency: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.shapes: dict[str, list[tuple[int, float, float]]] = {}
        self.service_periods: list[dict[str, Any]] = []
        self.service_exceptions: dict[date, dict[str, int]] = defaultdict(dict)
        self.trip_service_ids: set[str] = set()
        self._station_coordinates: list[tuple[str, float, float, dict[str, Any]]] = []
        self._load()
        self._station_coordinates = [
            (stop_id, math.radians(stop["latitude"]), math.radians(stop["longitude"]), stop)
            for stop_id, stop in self.stops.items()
            if stop["location_type"] in ("0", "")
        ]
        self._station_cos_latitudes = [math.cos(item[1]) for item in self._station_coordinates]

    def _load(self) -> None:
        if not self.feed_path.exists():
            raise FileNotFoundError(f"Metro GTFS file not found: {self.feed_path}")

        with zipfile.ZipFile(self.feed_path) as archive:
            names = set(archive.namelist())
            required = {"stops.txt", "routes.txt", "trips.txt", "stop_times.txt"}
            missing = required - names
            if missing:
                raise ValueError(f"GTFS feed is missing required files: {sorted(missing)}")

            for row in _read_csv(archive, "stops.txt"):
                try:
                    lat, lon = float(row["stop_lat"]), float(row["stop_lon"])
                except (KeyError, ValueError):
                    continue
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    continue
                stop_id = row.get("stop_id", "").strip()
                if stop_id:
                    self.stops[stop_id] = {
                        "stop_id": stop_id,
                        "name": row.get("stop_name", stop_id).strip(),
                        "latitude": lat,
                        "longitude": lon,
                        "parent_station": row.get("parent_station", "").strip() or None,
                        "location_type": row.get("location_type", "0"),
                    }

            for row in _read_csv(archive, "routes.txt"):
                route_id = row.get("route_id", "").strip()
                if route_id:
                    self.routes[route_id] = {
                        "route_id": route_id,
                        "short_name": row.get("route_short_name", "").strip(),
                        "long_name": row.get("route_long_name", "").strip(),
                        "color": row.get("route_color", "").strip() or None,
                        "text_color": row.get("route_text_color", "").strip() or None,
                        "route_type": row.get("route_type", ""),
                        "agency_id": row.get("agency_id", "").strip() or None,
                    }

            for row in _read_csv(archive, "calendar.txt"):
                start, end = _gtfs_date(row.get("start_date", "")), _gtfs_date(row.get("end_date", ""))
                if start and end:
                    self.service_periods.append({
                        "service_id": row.get("service_id", ""),
                        "start_date": start.isoformat(),
                        "end_date": end.isoformat(),
                        "weekdays": {day: row.get(day, "0") == "1" for day in
                                     ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")},
                    })

            for row in _read_csv(archive, "calendar_dates.txt"):
                exception_date = _gtfs_date(row.get("date", ""))
                service_id = row.get("service_id", "").strip()
                try:
                    exception_type = int(row.get("exception_type", ""))
                except ValueError:
                    continue
                if exception_date and service_id and exception_type in (1, 2):
                    self.service_exceptions[exception_date][service_id] = exception_type

            shape_rows: dict[str, list[tuple[int, float, float]]] = defaultdict(list)
            for row in _read_csv(archive, "shapes.txt"):
                try:
                    shape_id = row["shape_id"]
                    sequence = int(row["shape_pt_sequence"])
                    lat, lon = float(row["shape_pt_lat"]), float(row["shape_pt_lon"])
                except (KeyError, ValueError):
                    continue
                shape_rows[shape_id].append((sequence, lat, lon))
            self.shapes = {
                shape_id: sorted(points)
                for shape_id, points in shape_rows.items()
                if len(points) >= 2
            }

            trips = {}
            for row in _read_csv(archive, "trips.txt"):
                trip_id = row.get("trip_id", "")
                if trip_id:
                    service_id = row.get("service_id", "").strip()
                    if service_id:
                        self.trip_service_ids.add(service_id)
                    trips[trip_id] = {
                        "route_id": row.get("route_id", ""),
                        "shape_id": row.get("shape_id", ""),
                        "service_id": row.get("service_id", ""),
                    }

            sequences: dict[str, list[tuple[int, str]]] = defaultdict(list)
            for row in _read_csv(archive, "stop_times.txt"):
                try:
                    sequence = int(row.get("stop_sequence", ""))
                except ValueError:
                    continue
                trip_id, stop_id = row.get("trip_id", ""), row.get("stop_id", "")
                if trip_id in trips and stop_id in self.stops:
                    sequences[trip_id].append((sequence, stop_id))

            seen_edges: set[tuple[str, str, str, str, str]] = set()
            for trip_id, entries in sequences.items():
                trip = trips[trip_id]
                route_id, shape_id = trip["route_id"], trip["shape_id"]
                if route_id not in self.routes:
                    continue
                entries.sort()
                shape_points = self.shapes.get(shape_id, [])
                for (_, from_id), (_, to_id) in zip(entries, entries[1:]):
                    key = (from_id, to_id, route_id, shape_id, trip["service_id"])
                    if key in seen_edges:
                        continue
                    seen_edges.add(key)
                    a, b = self.stops[from_id], self.stops[to_id]
                    distance = _distance_m(a, b)
                    if distance <= 0:
                        continue
                    geometry = self._segment_geometry(shape_points, a, b)
                    duration = distance / (DEFAULT_METRO_SPEED_KMPH * 1000 / 3600)
                    self.adjacency[from_id].append({
                        "to": to_id,
                        "route_id": route_id,
                        "shape_id": shape_id or None,
                        "geometry": geometry,
                        "distance_m": distance,
                        "duration_s": duration,
                        "transfer": False,
                        "service_id": trip["service_id"],
                    })

            for row in _read_csv(archive, "transfers.txt"):
                from_id, to_id = row.get("from_stop_id", ""), row.get("to_stop_id", "")
                if from_id not in self.stops or to_id not in self.stops:
                    continue
                try:
                    transfer_type = int(row.get("transfer_type") or "0")
                except ValueError:
                    transfer_type = 0
                # GTFS transfer_type=3 explicitly prohibits this transfer.
                if transfer_type == 3:
                    continue
                try:
                    transfer_s = float(row.get("min_transfer_time") or DEFAULT_TRANSFER_SECONDS)
                except ValueError:
                    transfer_s = DEFAULT_TRANSFER_SECONDS
                if transfer_type == 2 and not row.get("min_transfer_time"):
                    transfer_s = DEFAULT_TRANSFER_SECONDS
                self.adjacency[from_id].append({
                    "to": to_id,
                    "route_id": None,
                    "shape_id": None,
                    "geometry": [
                        [self.stops[from_id]["latitude"], self.stops[from_id]["longitude"]],
                        [self.stops[to_id]["latitude"], self.stops[to_id]["longitude"]],
                    ],
                    "distance_m": _distance_m(self.stops[from_id], self.stops[to_id]),
                    "duration_s": max(60.0, transfer_s),
                    "transfer": True,
                })

        if not self.stops or not self.adjacency:
            raise ValueError("GTFS feed contains no usable metro station connectivity.")

    @staticmethod
    def _segment_geometry(
        shape_points: list[tuple[int, float, float]],
        start: dict[str, Any],
        end: dict[str, Any],
    ) -> list[list[float]]:
        if not shape_points:
            return [[start["latitude"], start["longitude"]], [end["latitude"], end["longitude"]]]

        def nearest_index(point: dict[str, Any]) -> int:
            return min(
                range(len(shape_points)),
                key=lambda index: _distance_m(
                    point,
                    {"latitude": shape_points[index][1], "longitude": shape_points[index][2]},
                ),
            )

        start_index, end_index = nearest_index(start), nearest_index(end)
        if start_index <= end_index:
            selected = shape_points[start_index:end_index + 1]
        else:
            selected = list(reversed(shape_points[end_index:start_index + 1]))
        coordinates = [[lat, lon] for _, lat, lon in selected]
        if not coordinates:
            coordinates = [[start["latitude"], start["longitude"]], [end["latitude"], end["longitude"]]]
        return coordinates

    def _active_service_ids(self, service_date: date) -> set[str]:
        """Resolve weekly calendar rules plus GTFS calendar-date exceptions."""
        weekday_key = service_date.strftime("%A").lower()
        active = {
            period["service_id"]
            for period in self.service_periods
            if _gtfs_date(period["start_date"].replace("-", "")) <= service_date
            <= _gtfs_date(period["end_date"].replace("-", ""))
            and period["weekdays"].get(weekday_key, False)
        }
        # Feeds without calendar.txt may still be useful as static topology.
        if not self.service_periods:
            active.update(self.trip_service_ids)
        for service_id, exception_type in self.service_exceptions.get(service_date, {}).items():
            if exception_type == 1:
                active.add(service_id)
            elif exception_type == 2:
                active.discard(service_id)
        return active

    def status(self) -> dict[str, Any]:
        today = date.today()
        coverage_start = min((p["start_date"] for p in self.service_periods), default=None)
        coverage_end = max((p["end_date"] for p in self.service_periods), default=None)
        active_today = self._active_service_ids(today)
        return {
            "status": "ready",
            "feed_file": self.feed_path.name,
            "stations": len(self.stops),
            "routes": len(self.routes),
            "directed_connections": sum(len(edges) for edges in self.adjacency.values()),
            "shapes": len(self.shapes),
            "service_calendar": {
                "coverage_start": coverage_start,
                "coverage_end": coverage_end,
                "covers_today": bool(active_today),
                "active_service_ids_today": sorted(active_today),
                "calendar_date_exceptions": sum(len(items) for items in self.service_exceptions.values()),
            },
            "routing": "GTFS stop sequences, service calendar, explicit transfers and route shapes",
            "timetable_status": "not_used",
            "time_estimates": "distance-based estimate; not a published timetable",
            "live_departures": False,
        }

    def nearby_stations(self, latitude: float, longitude: float, limit: int = 5) -> list[dict[str, Any]]:
        """Return nearest platforms with a cached coordinate index."""
        if not self._station_coordinates or limit <= 0:
            return []
        lat1, lon1 = math.radians(latitude), math.radians(longitude)
        cos_lat1 = math.cos(lat1)
        distances = []
        for index, (_, lat2, lon2, stop) in enumerate(self._station_coordinates):
            dlat, dlon = lat2 - lat1, lon2 - lon1
            haversine = math.sin(dlat / 2) ** 2 + cos_lat1 * self._station_cos_latitudes[index] * math.sin(dlon / 2) ** 2
            distance = 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, haversine)))
            distances.append((distance, stop))
        distances.sort(key=lambda item: item[0])
        return [{**stop, "distance_m": round(distance)} for distance, stop in distances[:limit]]

    def plan(self, origin: dict[str, Any], destination: dict[str, Any]) -> dict[str, Any]:
        import heapq

        origin_station = self.nearby_stations(origin["latitude"], origin["longitude"], 1)
        destination_station = self.nearby_stations(destination["latitude"], destination["longitude"], 1)
        if not origin_station or not destination_station:
            raise ValueError("No metro stations are available in the loaded feed.")
        start, end = origin_station[0], destination_station[0]
        if start["distance_m"] > MAX_ACCESS_WALK_METERS or end["distance_m"] > MAX_ACCESS_WALK_METERS:
            raise ValueError("Nearest metro station is more than 2 km away. Metro-only routing is not suitable for this journey.")

        service_date = date.today()
        active_services = self._active_service_ids(service_date)
        if not active_services:
            raise ValueError("The GTFS feed has no active metro service for today according to its calendar.")

        start_id, end_id = start["stop_id"], end["stop_id"]
        queue = [(0.0, start_id)]
        best = {start_id: 0.0}
        previous: dict[str, tuple[str, dict[str, Any]]] = {}

        while queue:
            cost, current = heapq.heappop(queue)
            if cost != best.get(current):
                continue
            if current == end_id:
                break
            for edge in self.adjacency.get(current, []):
                if not edge["transfer"] and edge.get("service_id") not in active_services:
                    continue
                next_cost = cost + edge["duration_s"]
                if next_cost < best.get(edge["to"], float("inf")):
                    best[edge["to"]] = next_cost
                    previous[edge["to"]] = (current, edge)
                    heapq.heappush(queue, (next_cost, edge["to"]))

        if end_id not in best:
            raise ValueError("No connected metro journey was found between the nearest stations.")

        path_edges = []
        cursor = end_id
        while cursor != start_id:
            parent, edge = previous[cursor]
            path_edges.append((parent, cursor, edge))
            cursor = parent
        path_edges.reverse()

        legs = []
        for from_id, to_id, edge in path_edges:
            route = self.routes.get(edge["route_id"], {}) if edge["route_id"] else {}
            line_name = route.get("long_name") or route.get("short_name") or "Metro"
            legs.append({
                "mode": "walk" if edge["transfer"] else "metro",
                "from": self.stops[from_id],
                "to": self.stops[to_id],
                "line": line_name,
                "line_id": edge["route_id"],
                "line_color": route.get("color"),
                "agency_id": route.get("agency_id"),
                "shape_id": edge["shape_id"],
                "geometry": edge["geometry"],
                "distance_m": round(edge["distance_m"]),
                "duration_seconds": round(edge["duration_s"]),
                "transfer": edge["transfer"],
                "instructions": (
                    [f"Transfer from {self.stops[from_id]['name']} to {self.stops[to_id]['name']}."]
                    if edge["transfer"] else
                    [f"Board {line_name} at {self.stops[from_id]['name']} and alight at {self.stops[to_id]['name']}."]
                ),
            })

        total_seconds = sum(leg["duration_seconds"] for leg in legs)
        transfer_count = sum(1 for leg in legs if leg["transfer"])
        return {
            "status": "indicative",
            "service_date": service_date.isoformat(),
            "active_service_ids": sorted(active_services),
            "origin_station": start,
            "destination_station": end,
            "access_walk_m": start["distance_m"],
            "egress_walk_m": end["distance_m"],
            "estimated_metro_duration_seconds": total_seconds,
            "total_metro_distance_m": sum(leg["distance_m"] for leg in legs if leg["mode"] == "metro"),
            "total_transfer_walk_m": sum(leg["distance_m"] for leg in legs if leg["mode"] == "walk"),
            "estimated_total_duration_seconds": total_seconds + (start["distance_m"] + end["distance_m"]) / 1.25,
            "transfer_count": transfer_count,
            "legs": legs,
            "data_quality": {
                "source": "Static GTFS feed supplied by project operator",
                "schedule_used": False,
                "fare_available": False,
                "live_status": False,
                "warning": "Indicative route using GTFS station order and shapes. Travel times are distance-based estimates, not live or timetable predictions. Confirm service and interchange details with the operator before travelling.",
            },
        }
