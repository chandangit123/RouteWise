"""Unified journey response assembly over the existing road and GTFS engines.

This layer compares complete road-only and metro-based itineraries. It does not
claim mixed car/metro transfers: no verified park-and-ride or pedestrian graph
currently connects the road graph to metro entrances.
"""
from __future__ import annotations

from typing import Any

WALK_SPEED_MPS = 1.25
TRANSFER_PENALTY_SECONDS = 240.0


def _point(location: dict[str, Any]) -> list[float]:
    return [float(location["latitude"]), float(location["longitude"])]


class JourneyPlanner:
    def __init__(self, road_router: Any, metro_router: Any = None):
        self.road_router = road_router
        self.metro_router = metro_router

    def _road_alternatives(self, origin: dict, destination: dict) -> list[dict]:
        routes = self.road_router.compare_routes(origin, destination)
        alternatives = []
        for mode in ("fastest", "shortest", "cheapest"):
            route = routes.get(mode, {})
            if not route.get("found"):
                continue
            geometry = self.road_router.get_route_geometry(route["path"], mode)
            access_m = round(float(route["source_node"].get("snap_distance_km", 0)) * 1000)
            egress_m = round(float(route["destination_node"].get("snap_distance_km", 0)) * 1000)
            duration_s = round(float(route["estimated_time_hours"]) * 3600)
            legs = [{
                "mode": "car",
                "start": {"name": origin["name"], "coordinates": _point(origin)},
                "end": {"name": destination["name"], "coordinates": _point(destination)},
                "geometry": geometry["geometry"],
                "distance_m": round(float(route["total_distance_km"]) * 1000),
                "duration_seconds": duration_s,
                "fare": {"amount": round(float(route["estimated_cost_inr"]), 2), "currency": "INR",
                         "status": "modelled_estimate", "source": "road graph cost model"},
                "instructions": [f"Follow the {mode} road route through {len(route['path'])} road nodes."],
                "data_source": "OpenStreetMap-derived RouteWise road graph",
                "estimate_status": "network_model_estimate",
            }]
            alternatives.append({
                "id": f"road-{mode}",
                "mode": "road",
                "label": f"{mode.title()} road route",
                "legs": legs,
                "total_distance_m": round(float(route["total_distance_km"]) * 1000),
                "estimated_duration_seconds": duration_s,
                "walking_distance_m": access_m + egress_m,
                "walking_duration_seconds": round((access_m + egress_m) / WALK_SPEED_MPS),
                "transfer_count": 0,
                "fare": legs[0]["fare"],
                "road_optimization": mode,
                "source_node": route["source_node"],
                "destination_node": route["destination_node"],
                "geometry": geometry["geometry"],
                "data_quality": {
                    "road_graph": "osm_derived",
                    "traffic": geometry.get("traffic_type", "simulated"),
                    "traffic_scenario": geometry.get("traffic_scenario", "normal"),
                    "endpoint_access": "straight_line_snap_distance_estimate",
                    "fare": "modelled_cost_not_operator_quote",
                    "timetable_used": False,
                },
            })
        return alternatives

    def _metro_alternatives(self, origin: dict, destination: dict, strategy: str, limit: int) -> list[dict]:
        if self.metro_router is None:
            return []
        metro_strategy = {
            "fastest": "fastest",
            "fewest_transfers": "fewest_transfers",
            "balanced": "balanced",
        }.get(strategy, "fastest")
        try:
            result = self.metro_router.plan(origin, destination, metro_strategy, limit)
        except ValueError:
            return []
        alternatives = []
        for item in result.get("alternatives", []):
            legs = []
            for leg in item.get("legs", []):
                start, end = leg["from"], leg["to"]
                legs.append({
                    "mode": "walk" if leg.get("transfer") else "metro",
                    "start": {"name": start["name"], "coordinates": [start["latitude"], start["longitude"]]},
                    "end": {"name": end["name"], "coordinates": [end["latitude"], end["longitude"]]},
                    "geometry": leg.get("geometry", []),
                    "distance_m": leg.get("distance_m", 0),
                    "duration_seconds": leg.get("duration_seconds", 0),
                    "fare": {"amount": None, "currency": "INR", "status": "unavailable", "source": None},
                    "instructions": [f"Transfer between {start['name']} and {end['name']}." if leg.get("transfer")
                                     else f"Take {leg.get('line', 'Metro')} from {start['name']} to {end['name']}."],
                    "data_source": "configured static GTFS feed",
                    "estimate_status": "distance_based_estimate",
                    "line": leg.get("line"),
                    "line_id": leg.get("line_id"),
                    "line_color": leg.get("line_color"),
                })
            # Include access/egress as explicit estimated walk legs without
            # inventing pedestrian geometry or station entrance coordinates.
            first, last = item["origin_station"], item["destination_station"]
            access = item["access_walk_m"]
            egress = item["egress_walk_m"]
            if access:
                legs.insert(0, {
                    "mode": "walk", "start": {"name": origin["name"], "coordinates": _point(origin)},
                    "end": {"name": first["name"], "coordinates": [first["latitude"], first["longitude"]]},
                    "geometry": [], "distance_m": access,
                    "duration_seconds": item["estimated_access_seconds"],
                    "fare": {"amount": None, "currency": "INR", "status": "unavailable", "source": None},
                    "instructions": [f"Walk approximately {access} m to {first['name']} (straight-line estimate)."],
                    "data_source": "GTFS stop coordinates; geodesic estimate",
                    "estimate_status": "not_pedestrian_routed",
                })
            if egress:
                legs.append({
                    "mode": "walk", "start": {"name": last["name"], "coordinates": [last["latitude"], last["longitude"]]},
                    "end": {"name": destination["name"], "coordinates": _point(destination)},
                    "geometry": [], "distance_m": egress,
                    "duration_seconds": item["estimated_egress_seconds"],
                    "fare": {"amount": None, "currency": "INR", "status": "unavailable", "source": None},
                    "instructions": [f"Walk approximately {egress} m from {last['name']} (straight-line estimate)."],
                    "data_source": "GTFS stop coordinates; geodesic estimate",
                    "estimate_status": "not_pedestrian_routed",
                })
            alternatives.append({
                "id": item["alternative_id"],
                "mode": "metro",
                "label": f"Metro via {first['name']} → {last['name']}",
                "legs": legs,
                "total_distance_m": item["total_metro_distance_m"] + item["walking_distance_m"] - item["total_transfer_walk_m"],
                "estimated_duration_seconds": item["estimated_total_duration_seconds"],
                "walking_distance_m": item["walking_distance_m"],
                "walking_duration_seconds": item["estimated_access_seconds"] + item["estimated_egress_seconds"] + round(item["total_transfer_walk_m"] / WALK_SPEED_MPS),
                "transfer_count": item["transfer_count"],
                "fare": {"amount": None, "currency": "INR", "status": "unavailable", "source": None},
                "candidate_pair": item["candidate_pair"],
                "data_quality": item["data_quality"],
                "optimization": item["optimization"],
            })
        return alternatives

    @staticmethod
    def _rank(item: dict, preference: str) -> tuple:
        duration = item["estimated_duration_seconds"]
        walking = item["walking_distance_m"]
        transfers = item["transfer_count"]
        if preference == "cheapest":
            amount = item["fare"].get("amount")
            return (amount if amount is not None else float("inf"), duration)
        if preference == "least_walking":
            return (walking, duration)
        if preference == "fewest_transfers":
            return (transfers, duration)
        if preference == "balanced":
            # Generalized time: 1.2x walking time + 4-minute transfer penalty.
            generalized = duration + 0.2 * item["walking_duration_seconds"] + TRANSFER_PENALTY_SECONDS * transfers
            return (generalized, duration, walking, transfers)
        return (duration, transfers, walking)

    def plan(self, origin: dict, destination: dict, preference: str = "fastest",
             modes: list[str] | None = None, alternatives: int = 5) -> dict:
        allowed = set(modes or ["car", "metro"])
        unknown = allowed - {"car", "metro", "walk"}
        if unknown:
            raise ValueError(f"Unsupported transport modes: {', '.join(sorted(unknown))}")
        if preference not in {"fastest", "cheapest", "least_walking", "fewest_transfers", "balanced"}:
            raise ValueError("Unsupported journey preference.")
        if "walk" in allowed:
            raise ValueError("Walking-only routing is unavailable until a pedestrian network is configured.")
        candidates = []
        if "car" in allowed:
            candidates.extend(self._road_alternatives(origin, destination))
        if "metro" in allowed:
            candidates.extend(self._metro_alternatives(origin, destination, preference, alternatives))
        if preference == "cheapest":
            candidates = [item for item in candidates if item["fare"]["amount"] is not None]
            if not candidates:
                raise ValueError("Cheapest comparison is unavailable because no candidate has a supported fare/cost value.")
        if preference == "least_walking":
            candidates = [item for item in candidates if item["walking_distance_m"] is not None]
        if not candidates:
            raise ValueError("No journey could be calculated for the permitted transport modes and available network data.")
        candidates.sort(key=lambda item: self._rank(item, preference))
        for index, item in enumerate(candidates):
            item["rank"] = index + 1
            item["recommendation_reason"] = (
                f"Ranked for {preference.replace('_', ' ')} using the returned duration, walking and transfer attributes."
            )
        selected = candidates[:max(1, min(int(alternatives), 8))]
        warnings = [
            "Road traffic is simulated unless live provider observations are explicitly reported.",
            "Metro travel time is distance-based; no timetable or live departures are used.",
            "Walking access and egress are straight-line estimates, not pedestrian routes.",
            "Road and metro are compared as complete alternatives; car-to-metro transfer routing is not yet connected.",
            "Road cost is a graph-model estimate, not a guaranteed operating cost. Metro fare is unavailable.",
        ]
        return {
            "status": "indicative",
            "preference": preference,
            "permitted_modes": sorted(allowed),
            "recommended_alternative_id": selected[0]["id"],
            "alternatives": selected,
            "candidate_count": len(candidates),
            "capabilities": {
                "road": self.road_router is not None,
                "metro": self.metro_router is not None,
                "pedestrian_network": False,
                "live_traffic": False,
                "timetable_routing": False,
                "verified_fares": False,
                "mixed_mode_transfers": False,
            },
            "warnings": warnings,
        }
