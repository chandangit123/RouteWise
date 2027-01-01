
import csv
import json
from pathlib import Path

import numpy as np

from .road_network import (
    load_road_network,
    NETWORK_DIR,
    NCR_NETWORK_DIR
)
from . import dijkstra_engine as engine

TRAFFIC_SCENARIOS = {
    "normal": {
        "motorway": 1.0,
        "trunk": 1.0,
        "primary": 1.0,
        "secondary": 1.0,
        "tertiary": 1.0,
        "residential": 1.0,
        "unclassified": 1.0,
        "service": 1.0,
        "default": 1.0
    },
    "moderate": {
        "motorway": 1.25,
        "trunk": 1.35,
        "primary": 1.45,
        "secondary": 1.35,
        "tertiary": 1.25,
        "residential": 1.15,
        "unclassified": 1.15,
        "service": 1.10,
        "default": 1.20
    },
    "heavy": {
        "motorway": 1.60,
        "trunk": 1.80,
        "primary": 2.00,
        "secondary": 1.80,
        "tertiary": 1.60,
        "residential": 1.35,
        "unclassified": 1.35,
        "service": 1.20,
        "default": 1.40
    }
}

EARTH_RADIUS_KM = 6371.0088
MAX_SNAP_DISTANCE_KM = 2.5
# Bound route-aware snapping work: each candidate invokes a C++ shortest-path search.
MAX_DESTINATION_CANDIDATES = 16

class RealRoadRouter:

    def __init__(self, network_dir=None):

        print("\nInitializing real-road router...")

        # Prefer NCR, but retain Delhi as a fallback.
        if network_dir is not None:
            self.network_dir = Path(network_dir)
        elif (
            (NCR_NETWORK_DIR / "nodes.csv").exists()
            and (NCR_NETWORK_DIR / "edges.csv").exists()
        ):
            self.network_dir = NCR_NETWORK_DIR
        else:
            self.network_dir = NETWORK_DIR

        print(f"Active network: {self.network_dir}")

        self.graph, self.nodes, self.edge_count = load_road_network(
            self.network_dir
        )

        print("Building road geometry index...")
        self.edge_index = self.load_edge_geometry_index()
        print("Road geometry index ready.")

        self.node_ids = list(self.nodes.keys())

        self.latitudes = np.radians(
            np.array([
                self.nodes[node_id]["latitude"]
                for node_id in self.node_ids
            ])
        )

        self.longitudes = np.radians(
            np.array([
                self.nodes[node_id]["longitude"]
                for node_id in self.node_ids
            ])
        )

        print("Real-road router initialized successfully.")


    def apply_traffic_scenario(self, scenario: str):
        """
        Apply a simulated traffic scenario to the C++ routing graph
        and synchronize the Python geometry index.
        """

        scenario = scenario.strip().lower()

        if scenario not in TRAFFIC_SCENARIOS:
            raise ValueError(
                f"Invalid traffic scenario: {scenario}"
            )

        multipliers = TRAFFIC_SCENARIOS[scenario]

        # Update the actual C++ Dijkstra graph.
        self.graph.update_traffic_by_road_type(multipliers)

        # Synchronize traffic values used for route geometry selection.
        updated_edges = 0

        for options in self.edge_index.values():
            for edge in options:
                road_type = edge["road_type"]

                edge["traffic"] = multipliers.get(
                    road_type,
                    multipliers.get("default", 1.0)
                )

                updated_edges += 1

        self.active_traffic_scenario = scenario

        return {
            "scenario": scenario,
            "updated_edges": updated_edges,
            "multipliers": multipliers,
            "traffic_type": "simulated"
        }
    # --------------------------------------------------
    # CALCULATE DISTANCES TO ALL ROAD NODES
    # --------------------------------------------------

    def calculate_snap_distances(self, latitude, longitude):

        latitude_rad = np.radians(latitude)
        longitude_rad = np.radians(longitude)

        delta_lat = self.latitudes - latitude_rad
        delta_lon = self.longitudes - longitude_rad

        a = (
            np.sin(delta_lat / 2) ** 2
            + np.cos(latitude_rad)
            * np.cos(self.latitudes)
            * np.sin(delta_lon / 2) ** 2
        )

        distances = (
            2
            * EARTH_RADIUS_KM
            * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
        )

        return distances

    # --------------------------------------------------
    # FIND NEAREST ROAD NODE
    # --------------------------------------------------

    def find_nearest_node(self, latitude, longitude):

        distances = self.calculate_snap_distances(
            latitude,
            longitude
        )

        nearest_index = int(np.argmin(distances))
        nearest_node_id = self.node_ids[nearest_index]

        return {
            "node_id": nearest_node_id,
            "latitude": self.nodes[nearest_node_id]["latitude"],
            "longitude": self.nodes[nearest_node_id]["longitude"],
            "snap_distance_km": float(distances[nearest_index])
        }

    # --------------------------------------------------
    # FIND NEAREST DESTINATION CANDIDATES
    # --------------------------------------------------

    def find_destination_candidates(self, latitude, longitude):

        distances = self.calculate_snap_distances(
            latitude,
            longitude
        )

        valid_indices = np.flatnonzero(
            distances <= MAX_SNAP_DISTANCE_KM
        )

        if len(valid_indices) == 0:
            return []

        # Sort candidates by distance from the requested location.
        sorted_indices = valid_indices[
            np.argsort(distances[valid_indices])[:MAX_DESTINATION_CANDIDATES]
        ]

        
        candidates = []

        for index in sorted_indices:

            node_id = self.node_ids[int(index)]

            candidates.append({
                "node_id": node_id,
                "latitude": self.nodes[node_id]["latitude"],
                "longitude": self.nodes[node_id]["longitude"],
                "snap_distance_km": float(distances[index])
            })

        return candidates

   
    # --------------------------------------------------
    # RESOLVE ROUTE ENDPOINTS
    # --------------------------------------------------

    def resolve_route_endpoints(self, source, destination):

        source_node = self.find_nearest_node(
            source["latitude"],
            source["longitude"]
        )

        if source_node["snap_distance_km"] > MAX_SNAP_DISTANCE_KM:
            raise ValueError(
                "Source location is outside the supported road network area."
            )

        destination_candidates = self.find_destination_candidates(
            destination["latitude"],
            destination["longitude"]
        )

        if not destination_candidates:
            raise ValueError(
                "Destination location is outside the supported road network area."
            )

        selected_destination = None
        snap_strategy = "nearest"

        # Check directed reachability using a bounded set of nearest candidates.
        # Reachability is independent of the optimization objective.
        for index, candidate in enumerate(destination_candidates):

            candidate_result = self.graph.calculate_optimal_route(
                source_node["node_id"],
                candidate["node_id"],
                engine.OptimizationMode.SHORTEST
            )

            if candidate_result.found:
                selected_destination = candidate

                if index > 0:
                    snap_strategy = "route_aware"

                break

        return {
            "source_node": source_node,
            "destination_node": (
                selected_destination
                if selected_destination is not None
                else destination_candidates[0]
            ),
            "selected_destination": selected_destination,
            "snap_strategy": snap_strategy
        }

    # --------------------------------------------------
    # CALCULATE ROUTE USING RESOLVED ENDPOINTS
    # --------------------------------------------------

    def calculate_resolved_route(
        self,
        source_node,
        destination_node,
        mode,
        snap_strategy
    ):

        modes = {
            "shortest": engine.OptimizationMode.SHORTEST,
            "cheapest": engine.OptimizationMode.CHEAPEST,
            "fastest": engine.OptimizationMode.FASTEST
        }

        result = self.graph.calculate_optimal_route(
            source_node["node_id"],
            destination_node["node_id"],
            modes[mode]
        )

        if not result.found:
            return {
                "found": False,
                "mode": mode,
                "source_node": source_node,
                "destination_node": destination_node,
                "snap_strategy": "no_reachable_candidate"
            }

        path = list(result.path)

        return {
            "found": True,
            "mode": mode,
            "path": path,
            "total_distance_km": result.total_distance,
            "estimated_cost_inr": result.total_cost,
            "estimated_time_hours": result.total_time,
            "total_weight": result.total_weight,
            "number_of_road_nodes": len(path),
            "source_node": source_node,
            "destination_node": destination_node,
            "snap_strategy": snap_strategy
        }

    # --------------------------------------------------
    # CALCULATE OPTIMAL ROAD ROUTE
    # --------------------------------------------------

    def calculate_route(self, source, destination, mode):

        if mode not in ("shortest", "cheapest", "fastest"):
            raise ValueError(
                "Invalid mode. Choose shortest, cheapest or fastest."
            )

        context = self.resolve_route_endpoints(
            source,
            destination
        )

        if context["selected_destination"] is None:
            return {
                "found": False,
                "mode": mode,
                "source_node": context["source_node"],
                "destination_node": context["destination_node"],
                "snap_strategy": "no_reachable_candidate"
            }

        return self.calculate_resolved_route(
            context["source_node"],
            context["selected_destination"],
            mode,
            context["snap_strategy"]
        )

    # --------------------------------------------------
    # COMPARE THREE OPTIMIZATION MODES
    # --------------------------------------------------

    def compare_routes(self, source, destination):

        # Resolve snapping and directed reachability only once.
        context = self.resolve_route_endpoints(
            source,
            destination
        )

        results = {}

        modes = ["shortest", "cheapest", "fastest"]

        for mode in modes:

            if context["selected_destination"] is None:
                results[mode] = {
                    "found": False,
                    "mode": mode,
                    "source_node": context["source_node"],
                    "destination_node": context["destination_node"],
                    "snap_strategy": "no_reachable_candidate"
                }

            else:
                results[mode] = self.calculate_resolved_route(
                    context["source_node"],
                    context["selected_destination"],
                    mode,
                    context["snap_strategy"]
                )

        return results

    # --------------------------------------------------
    # COMPARE THREE OPTIMIZATION MODES
    # --------------------------------------------------

    

    # --------------------------------------------------
    # BUILD ROAD EDGE GEOMETRY INDEX
    # --------------------------------------------------

    def load_edge_geometry_index(self):

        edges_file = self.network_dir / "edges.csv"
        edge_index = {}

        if not edges_file.exists():
            raise FileNotFoundError(
                f"Road edges file not found: {edges_file}"
            )

        with open(
            edges_file,
            "r",
            encoding="utf-8",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {
                "source",
                "target",
                "distance_km",
                "cost_inr",
                "speed_kmph",
                "traffic_multiplier",
                "road_type",
                "geometry_json"
            }

            missing_columns = required_columns - set(
                reader.fieldnames or []
            )

            if missing_columns:
                raise ValueError(
                    f"Missing columns in edges.csv: {sorted(missing_columns)}"
                )

            for row in reader:

                key = (
                    row["source"],
                    row["target"]
                )

                edge_index.setdefault(key, []).append({
                    "distance": float(row["distance_km"]),
                    "cost": float(row["cost_inr"]),
                    "speed": float(row["speed_kmph"]),
                    "traffic": float(row["traffic_multiplier"]),
                    "road_type": str(row["road_type"]).strip().lower(),
                    "geometry": row["geometry_json"]
                })

        print(
            f"Indexed {len(edge_index):,} directed road connections."
        )

        return edge_index

    # --------------------------------------------------
    # GET GEOMETRY FOR A CALCULATED ROUTE
    # --------------------------------------------------

    
    def get_route_geometry(self, path, mode):

        if mode not in ("shortest", "cheapest", "fastest"):
            raise ValueError("Invalid route optimization mode.")

        if len(path) < 2:
            raise ValueError(
                "Route must contain at least two road nodes."
            )

        geometry = []
        segments = []
        road_distance = 0.0
        road_time_hours = 0.0

        for source, destination in zip(path, path[1:]):

            options = self.edge_index.get(
                (source, destination),
                []
            )

            if not options:
                raise ValueError(
                    f"Road geometry not found for segment "
                    f"{source} -> {destination}"
                )

            def edge_weight(edge):

                if mode == "shortest":
                    return edge["distance"]

                if mode == "cheapest":
                    return edge["cost"]

                return (
                    edge["distance"]
                    / edge["speed"]
                    * edge["traffic"]
                )

            selected_edge = min(
                options,
                key=edge_weight
            )

            road_distance += selected_edge["distance"]

            segment_time = (
                selected_edge["distance"]
                / selected_edge["speed"]
                * selected_edge["traffic"]
            )

            road_time_hours += segment_time

            coordinates = json.loads(
                selected_edge["geometry"]
            )

            segment_geometry = [
                [latitude, longitude]
                for longitude, latitude in coordinates
            ]

            segments.append({
                "geometry": segment_geometry,
                "road_type": selected_edge["road_type"],
                "traffic_multiplier": selected_edge["traffic"],
                "distance_km": selected_edge["distance"],
                "speed_kmph": selected_edge["speed"],
                "estimated_time_hours": segment_time
            })

            for point in segment_geometry:

                if not geometry or geometry[-1] != point:
                    geometry.append(point)

        if not geometry:
            raise ValueError(
                "No geographic coordinates were found for this route."
            )

        return {
            "geometry": geometry,
            "segments": segments,
            "road_distance_km": round(road_distance, 4),
            "road_duration_hours": round(road_time_hours, 4),
            "geometry_source": "OpenStreetMap road-segment geometry",
            "traffic_type": "simulated",
            "traffic_scenario": getattr(
                self, "active_traffic_scenario", "normal"
            )
        }
