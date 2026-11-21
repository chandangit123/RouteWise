
import csv
import time
from pathlib import Path

import numpy as np

from backend.app import dijkstra_engine as engine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
NETWORK_DIR = PROJECT_ROOT / "data" / "road_network_ncr"

NODES_FILE = NETWORK_DIR / "nodes.csv"
EDGES_FILE = NETWORK_DIR / "edges.csv"

LOCATIONS = {
    "Connaught Place": (28.6315, 77.2167),
    "India Gate": (28.6129, 77.2295),
    "IGI Airport": (28.5562, 77.1000),
    "Gurugram Cyber Hub": (28.4950, 77.0890),
    "Noida Sector 18": (28.5708, 77.3261),
    "Faridabad Sector 15": (28.3960, 77.3100),
}


def haversine_km(lat1, lon1, lat2, lon2):
    radius = 6371.0

    lat1, lon1 = np.radians(lat1), np.radians(lon1)
    lat2, lon2 = np.radians(lat2), np.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    )

    return 2 * radius * np.arcsin(np.sqrt(a))


def load_nodes():
    print("\nLoading NCR nodes...")

    node_ids = []
    coordinates = []

    with open(NODES_FILE, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            node_ids.append(row["id"])
            coordinates.append([
                float(row["lat"]),
                float(row["lon"])
            ])

    coordinates = np.asarray(coordinates, dtype=np.float64)

    print(f"Loaded {len(node_ids):,} nodes.")

    return node_ids, coordinates


def load_cpp_graph(node_ids):
    print("\nInitializing C++ graph...")
    graph = engine.Graph()

    loaded_edges = 0

    print("Loading directed road edges...")

    with open(EDGES_FILE, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            graph.add_route(
                row["source"],
                row["target"],
                float(row["distance_km"]),
                float(row["cost_inr"]),
                float(row["speed_kmph"]),
                float(row["traffic_multiplier"]),
                False
            )

            loaded_edges += 1

            if loaded_edges % 100000 == 0:
                print(f"Loaded {loaded_edges:,} edges...")

    # Register nodes that have no outgoing or incoming edge.
    print("\nRegistering isolated nodes...")

    for index, node_id in enumerate(node_ids):
        graph.add_city(node_id)

        if (index + 1) % 200000 == 0:
            print(f"Checked {index + 1:,} nodes...")

    print("\nC++ graph loading complete.")
    print("C++ nodes:", graph.get_city_count())
    print("Directed edges loaded:", loaded_edges)

    return graph


def find_nearest_nodes(node_ids, coordinates):
    print("\nSnapping locations to road network...")

    nearest = {}

    for name, (latitude, longitude) in LOCATIONS.items():
        distances = haversine_km(
            latitude,
            longitude,
            coordinates[:, 0],
            coordinates[:, 1]
        )

        index = int(np.argmin(distances))

        nearest[name] = {
            "node_id": node_ids[index],
            "distance_km": float(distances[index]),
        }

        print(
            f"{name:25} "
            f"{nearest[name]['distance_km']:.3f} km"
        )

    return nearest


def test_routes(graph, nearest):
    print("\n========== DIRECTED ROUTE TESTS ==========")

    origin = "Connaught Place"

    destinations = [
        "India Gate",
        "IGI Airport",
        "Gurugram Cyber Hub",
        "Noida Sector 18",
        "Faridabad Sector 15",
    ]

    modes = {
        "SHORTEST": engine.OptimizationMode.SHORTEST,
        "CHEAPEST": engine.OptimizationMode.CHEAPEST,
        "FASTEST": engine.OptimizationMode.FASTEST,
    }

    # Forward direction tests
    for destination in destinations:
        source_id = nearest[origin]["node_id"]
        destination_id = nearest[destination]["node_id"]

        print(f"\n{origin} -> {destination}")

        for mode_name, mode in modes.items():
            start = time.perf_counter()

            result = graph.calculate_optimal_route(
                source_id,
                destination_id,
                mode
            )

            elapsed = time.perf_counter() - start

            if result.found:
                print(
                    f"  {mode_name:8} | "
                    f"Distance: {result.total_distance:.2f} km | "
                    f"Cost: Rs. {result.total_cost:.2f} | "
                    f"Time: {result.total_time * 60:.2f} min | "
                    f"Road nodes: {len(result.path)} | "
                    f"Calculation: {elapsed:.3f} sec"
                )
            else:
                print(
                    f"  {mode_name:8} | NO DIRECTED ROUTE | "
                    f"Calculation: {elapsed:.3f} sec"
                )

    # Reverse direction test for Faridabad
    print("\n========== FARIDABAD REVERSE ROUTE TEST ==========")

    cp_id = nearest["Connaught Place"]["node_id"]
    faridabad_id = nearest["Faridabad Sector 15"]["node_id"]

    for mode_name, mode in modes.items():
        start = time.perf_counter()

        result = graph.calculate_optimal_route(
            faridabad_id,
            cp_id,
            mode
        )

        elapsed = time.perf_counter() - start

        if result.found:
            print(
                f"  {mode_name:8} | "
                f"Distance: {result.total_distance:.2f} km | "
                f"Cost: Rs. {result.total_cost:.2f} | "
                f"Time: {result.total_time * 60:.2f} min | "
                f"Road nodes: {len(result.path)} | "
                f"Calculation: {elapsed:.3f} sec"
            )
        else:
            print(
                f"  {mode_name:8} | NO DIRECTED ROUTE | "
                f"Calculation: {elapsed:.3f} sec"
            )


def main():
    print("========== NCR C++ DIJKSTRA TEST ==========")

    if not NODES_FILE.exists():
        raise FileNotFoundError(f"Nodes file not found: {NODES_FILE}")

    if not EDGES_FILE.exists():
        raise FileNotFoundError(f"Edges file not found: {EDGES_FILE}")

    node_ids, coordinates = load_nodes()

    if len(node_ids) == 0:
        raise ValueError("The NCR nodes file is empty.")

    nearest = find_nearest_nodes(node_ids, coordinates)

    graph = load_cpp_graph(node_ids)

    test_routes(graph, nearest)

    print("\n========== TEST COMPLETED ==========")


if __name__ == "__main__":
    main()
