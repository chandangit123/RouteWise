"""Unified multimodal journey graph and candidate-based metro planner.

The graph is deliberately data-honest: GTFS supplies metro topology and shapes.
Until a pedestrian OSM graph is configured, origin/egress connectors are labelled
geodesic walking estimates, never represented as routed footpaths. Fare and
timetable objectives remain unavailable unless the feed supplies those data.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field
from typing import Any, Literal

from .transit_router import EARTH_RADIUS_M, MetroNetwork

Strategy = Literal["fastest", "cheapest", "fewest_transfers", "balanced"]
WALK_SPEED_MPS = 1.25
MAX_STATION_CANDIDATES = 8
MAX_ACCESS_METERS = 2_000
TRANSFER_PENALTY_SECONDS = 240.0


def haversine_m(a: dict[str, Any], b: dict[str, Any]) -> float:
    lat1, lon1 = math.radians(a["latitude"]), math.radians(a["longitude"])
    lat2, lon2 = math.radians(b["latitude"]), math.radians(b["longitude"])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    value = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, value)))


@dataclass(frozen=True)
class MobilityNode:
    node_id: str
    mode: str
    latitude: float
    longitude: float
    label: str
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MobilityEdge:
    source: str
    target: str
    mode: str
    duration_s: float
    distance_m: float
    route_id: str | None = None
    geometry: tuple[tuple[float, float], ...] = ()
    transfer: bool = False
    attributes: dict[str, Any] = field(default_factory=dict)


class MobilityGraph:
    """Mode-neutral directed graph; nodes/edges can host future transport modes."""

    def __init__(self) -> None:
        self.nodes: dict[str, MobilityNode] = {}
        self.adjacency: dict[str, list[MobilityEdge]] = {}

    def add_node(self, node: MobilityNode) -> None:
        self.nodes[node.node_id] = node
        self.adjacency.setdefault(node.node_id, [])

    def add_edge(self, edge: MobilityEdge) -> None:
        if edge.source not in self.nodes or edge.target not in self.nodes:
            raise ValueError("Both edge endpoints must exist in the mobility graph.")
        if edge.duration_s < 0 or edge.distance_m < 0:
            raise ValueError("Mobility edge duration and distance must be non-negative.")
        self.adjacency[edge.source].append(edge)


class MultimodalRouter:
    """Evaluate multiple access/egress station pairs and retain distinct journeys."""

    def __init__(self, metro: MetroNetwork, pedestrian_network: Any = None):
        self.metro = metro
        self.pedestrian_network = pedestrian_network
        self.graph = self._build_graph()

    def _build_graph(self) -> MobilityGraph:
        graph = MobilityGraph()
        for stop_id, stop in self.metro.stops.items():
            if stop.get("location_type", "0") not in ("0", ""):
                continue
            graph.add_node(MobilityNode(
                f"metro:{stop_id}", "metro_station", stop["latitude"],
                stop["longitude"], stop["name"], {"stop_id": stop_id},
            ))
        for source, edges in self.metro.adjacency.items():
            for edge in edges:
                target = edge["to"]
                if f"metro:{source}" not in graph.nodes or f"metro:{target}" not in graph.nodes:
                    continue
                route = self.metro.routes.get(edge.get("route_id"), {})
                graph.add_edge(MobilityEdge(
                    f"metro:{source}", f"metro:{target}",
                    "interchange_walk" if edge.get("transfer") else "metro",
                    float(edge["duration_s"]), float(edge["distance_m"]),
                    edge.get("route_id"),
                    tuple(tuple(point) for point in edge.get("geometry", [])),
                    bool(edge.get("transfer")),
                    {"shape_id": edge.get("shape_id"), "line": route.get("long_name") or route.get("short_name") or "Metro",
                     "line_color": route.get("color"), "agency_id": route.get("agency_id"),
                     "service_id": edge.get("service_id")},
                ))
        return graph

    def _candidate_stations(self, point: dict[str, Any], active: set[str]) -> list[dict[str, Any]]:
        candidates = self.metro.nearby_stations(
            point["latitude"], point["longitude"], MAX_STATION_CANDIDATES * 3
        )
        selected = []
        for station in candidates:
            if station["distance_m"] > MAX_ACCESS_METERS:
                continue
            # Keep distinct physical stations/platforms; GTFS stop IDs remain
            # separate where they represent line-specific boarding platforms.
            if ("metro:" + station["stop_id"]) in self.graph.nodes and station["stop_id"] not in {s["stop_id"] for s in selected}:
                selected.append(station)
            if len(selected) >= MAX_STATION_CANDIDATES:
                break
        return selected

    @staticmethod
    def _edge_weight(edge: MobilityEdge, strategy: Strategy) -> float:
        if strategy == "fewest_transfers":
            # Lexicographic handling is done in the search label; duration breaks ties.
            return edge.duration_s
        if strategy == "balanced":
            # Explicit generalized-time model: 1.2x walking time plus 4 min
            # per interchange. This is a preference model, not a monetary fare.
            walk_factor = 1.2 if edge.mode != "metro" else 1.0
            return edge.duration_s * walk_factor + (TRANSFER_PENALTY_SECONDS if edge.transfer else 0)
        return edge.duration_s

    def _shortest_path(self, start: str, end: str, active: set[str], strategy: Strategy) -> list[MobilityEdge] | None:
        # State includes current line so changing line without a GTFS transfer
        # edge is not silently treated as a valid interchange.
        initial = (start, None)
        queue: list[tuple[float, float, int, str, str | None]] = [(0.0, 0.0, 0, start, None)]
        best = {initial: (0.0, 0.0, 0)}
        previous: dict[tuple[str, str | None], tuple[tuple[str, str | None], MobilityEdge]] = {}
        final = None
        while queue:
            primary, duration, transfers, node, last_route = heapq.heappop(queue)
            state = (node, last_route)
            if (primary, duration, transfers) != best.get(state):
                continue
            if node == end:
                final = state
                break
            for edge in self.graph.adjacency.get(node, []):
                service = edge.attributes.get("service_id")
                if edge.mode == "metro" and service and service not in active:
                    continue
                next_route = edge.route_id if edge.mode == "metro" else last_route
                changed_line = bool(edge.mode == "metro" and last_route and edge.route_id != last_route)
                # A line change is valid only via an explicit transfer edge,
                # which resets route context when traversed.
                if changed_line:
                    continue
                if edge.transfer:
                    next_route = None
                next_transfers = transfers + int(edge.transfer)
                next_duration = duration + edge.duration_s
                next_primary = (
                    float(next_transfers) if strategy == "fewest_transfers"
                    else primary + edge.duration_s * (1.2 if edge.mode != "metro" else 1.0)
                         + (TRANSFER_PENALTY_SECONDS if edge.transfer else 0.0)
                         if strategy == "balanced" else next_duration
                )
                next_state = (edge.target, next_route)
                candidate = (next_primary, next_duration, next_transfers)
                old = best.get(next_state)
                if old is None or candidate < old:
                    best[next_state] = candidate
                    previous[next_state] = (state, edge)
                    heapq.heappush(queue, (next_primary, next_duration, next_transfers, edge.target, next_route))
        if final is None:
            return None
        path: list[MobilityEdge] = []
        cursor = final
        while cursor != initial:
            parent, edge = previous[cursor]
            path.append(edge)
            cursor = parent
        return list(reversed(path))

    def _journey(self, origin: dict[str, Any], destination: dict[str, Any],
                 start: dict[str, Any], end: dict[str, Any],
                 active: set[str], strategy: Strategy) -> dict[str, Any] | None:
        path = self._shortest_path(f"metro:{start['stop_id']}", f"metro:{end['stop_id']}", active, strategy)
        if path is None:
            return None
        access_m = float(start["distance_m"])
        egress_m = float(end["distance_m"])
        access_s, egress_s = access_m / WALK_SPEED_MPS, egress_m / WALK_SPEED_MPS
        metro_s = sum(e.duration_s for e in path)
        transfer_count = sum(e.transfer for e in path)
        legs = [{
            "mode": edge.mode,
            "from": self.metro.stops[edge.source.removeprefix("metro:")],
            "to": self.metro.stops[edge.target.removeprefix("metro:")],
            "line": edge.attributes.get("line", "Walk"),
            "line_id": edge.route_id,
            "line_color": edge.attributes.get("line_color"),
            "agency_id": edge.attributes.get("agency_id"),
            "shape_id": edge.attributes.get("shape_id"),
            "geometry": [list(point) for point in edge.geometry],
            "distance_m": round(edge.distance_m),
            "duration_seconds": round(edge.duration_s),
            "transfer": edge.transfer,
            "geometry_quality": "gtfs_shape" if edge.attributes.get("shape_id") else "gtfs_station_connector",
        } for edge in path]
        # The endpoint connectors are estimates until a routable pedestrian
        # network and verified station entrance locations are configured.
        return {
            "strategy": strategy,
            "origin_station": start,
            "destination_station": end,
            "access_walk_m": round(access_m),
            "egress_walk_m": round(egress_m),
            "estimated_access_seconds": round(access_s),
            "estimated_egress_seconds": round(egress_s),
            "estimated_metro_duration_seconds": round(metro_s),
            "estimated_total_duration_seconds": round(access_s + metro_s + egress_s),
            "total_metro_distance_m": round(sum(e.distance_m for e in path if e.mode == "metro")),
            "total_transfer_walk_m": round(sum(e.distance_m for e in path if e.transfer)),
            "transfer_count": transfer_count,
            "walking_distance_m": round(access_m + egress_m + sum(e.distance_m for e in path if e.transfer)),
            "legs": legs,
            "candidate_pair": [start["stop_id"], end["stop_id"]],
            "optimization": {
                "objective": strategy,
                "transfer_penalty_seconds": TRANSFER_PENALTY_SECONDS if strategy == "balanced" else 0,
                "walking_time_multiplier": 1.2 if strategy == "balanced" else 1.0,
            },
            "data_quality": {
                "pedestrian_network_used": self.pedestrian_network is not None,
                "access_geometry": "not_routed_geodesic_estimate",
                "station_entrances": "not_available_in_feed",
                "schedule_used": False,
                "fare_used": False,
                "live_status": False,
                "warning": "Walking access/egress are straight-line estimates, not pedestrian routes. Metro times are distance-based estimates, not published timetables. No fare or live disruption data is available.",
            },
        }

    def plan(self, origin: dict[str, Any], destination: dict[str, Any],
             strategy: Strategy = "fastest", alternatives: int = 3) -> dict[str, Any]:
        if strategy == "cheapest":
            raise ValueError("Cheapest routing is unavailable: the configured GTFS feed does not contain verified fare data.")
        if strategy not in ("fastest", "fewest_transfers", "balanced"):
            raise ValueError("Unsupported optimization strategy.")
        active = self.metro._active_service_ids(__import__("datetime").date.today())
        if not active:
            raise ValueError("The GTFS service calendar has no active service for today.")
        origins = self._candidate_stations(origin, active)
        destinations = self._candidate_stations(destination, active)
        if not origins or not destinations:
            raise ValueError("No connected metro stations were found within the 2 km access limit.")
        journeys = []
        for start in origins:
            for end in destinations:
                if start["stop_id"] == end["stop_id"]:
                    continue
                journey = self._journey(origin, destination, start, end, active, strategy)
                if journey:
                    journeys.append(journey)
        if not journeys:
            raise ValueError("No connected metro journey was found across the nearby station candidates.")
        def ranking(item):
            duration = item["estimated_total_duration_seconds"]
            transfers = item["transfer_count"]
            walking = item["walking_distance_m"]
            if strategy == "fewest_transfers":
                return (transfers, duration, walking)
            if strategy == "balanced":
                return (duration + TRANSFER_PENALTY_SECONDS * transfers + 0.2 * walking / WALK_SPEED_MPS, duration, transfers)
            return (duration, transfers, walking)

        journeys.sort(key=ranking)
        unique, signatures = [], set()
        for item in journeys:
            signature = (tuple(item["candidate_pair"]), tuple((leg["line_id"], leg["from"]["stop_id"], leg["to"]["stop_id"]) for leg in item["legs"]))
            if signature in signatures:
                continue
            signatures.add(signature)
            item["alternative_id"] = f"journey-{len(unique) + 1}"
            unique.append(item)
            if len(unique) >= max(1, min(alternatives, 5)):
                break
        return {
            "status": "indicative",
            "service_date": __import__("datetime").date.today().isoformat(),
            "active_service_ids": sorted(active),
            "strategy": strategy,
            "alternatives": unique,
            "recommended_alternative_id": unique[0]["alternative_id"],
            "candidate_counts": {"origin_stations": len(origins), "destination_stations": len(destinations), "evaluated_pairs": len(origins) * len(destinations)},
            "data_quality": unique[0]["data_quality"],
            "capabilities": {
                "pedestrian_network": self.pedestrian_network is not None,
                "verified_fares": False,
                "timetable_routing": False,
                "live_departures": False,
            },
        }
