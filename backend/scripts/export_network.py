
import csv
import json
from pathlib import Path

import osmnx as ox


PROJECT_ROOT = Path(__file__).resolve().parents[2]
NETWORK_DIR = PROJECT_ROOT / "data" / "road_network"

INPUT_FILE = NETWORK_DIR / "delhi_drive.graphml"
NODES_FILE = NETWORK_DIR / "nodes.csv"
EDGES_FILE = NETWORK_DIR / "edges.csv"

# Illustrative estimate only — not an actual fare or toll.
ESTIMATED_COST_PER_KM_INR = 8.0


def export_network():
    print("Loading downloaded road network...")
    graph = ox.io.load_graphml(filepath=INPUT_FILE)

    print("Adding estimated road speeds...")
    graph = ox.routing.add_edge_speeds(
        graph,
        fallback=30
    )

    graph = ox.routing.add_edge_travel_times(graph)

    # Export nodes
    print("Exporting nodes...")

    with open(NODES_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["node_id", "latitude", "longitude"])

        for node_id, data in graph.nodes(data=True):
            writer.writerow([
                str(node_id),
                data["y"],
                data["x"]
            ])

    # Export directed edges
    print("Exporting directed road segments...")

    with open(EDGES_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "source",
            "target",
            "distance_km",
            "cost_inr",
            "speed_kmph",
            "traffic_multiplier",
            "travel_time_seconds",
            "road_type",
            "geometry_json"
        ])

        for source, target, key, data in graph.edges(
            keys=True,
            data=True
        ):
            distance_km = float(data["length"]) / 1000.0
            speed_kmph = float(data.get("speed_kph", 30))
            travel_time = float(data.get("travel_time", 0))

            # Baseline estimate. We'll make this configurable later.
            estimated_cost = (
                distance_km * ESTIMATED_COST_PER_KM_INR
            )

            highway = data.get("highway", "unknown")
            if isinstance(highway, list):
                road_type = "|".join(map(str, highway))
            else:
                road_type = str(highway)

            geometry = data.get("geometry")

            if geometry is not None:
                coordinates = [
                    [float(lon), float(lat)]
                    for lon, lat in geometry.coords
                ]
            else:
                source_data = graph.nodes[source]
                target_data = graph.nodes[target]

                coordinates = [
                    [float(source_data["x"]), float(source_data["y"])],
                    [float(target_data["x"]), float(target_data["y"])]
                ]

            writer.writerow([
                str(source),
                str(target),
                distance_km,
                estimated_cost,
                speed_kmph,
                1.0,
                travel_time,
                road_type,
                json.dumps(coordinates, separators=(",", ":"))
            ])

    print("\nExport completed!")
    print("--------------------------------")
    print("Nodes:", len(graph.nodes))
    print("Directed edges:", len(graph.edges))
    print("Node file:", NODES_FILE)
    print("Edge file:", EDGES_FILE)
    print("--------------------------------")


if __name__ == "__main__":
    export_network()
