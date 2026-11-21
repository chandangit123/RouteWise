
import csv
from pathlib import Path

from . import dijkstra_engine as engine

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Original Delhi network
NETWORK_DIR = PROJECT_ROOT / "data" / "road_network"

# Expanded NCR network
NCR_NETWORK_DIR = PROJECT_ROOT / "data" / "road_network_ncr"


def load_road_network(network_dir: Path = NETWORK_DIR):
    network_dir = Path(network_dir)

    nodes_file = network_dir / "nodes.csv"
    edges_file = network_dir / "edges.csv"

    if not nodes_file.exists():
        raise FileNotFoundError(f"Nodes file not found: {nodes_file}")

    if not edges_file.exists():
        raise FileNotFoundError(f"Edges file not found: {edges_file}")

    print(f"\nLoading road network from: {network_dir}")

    graph = engine.Graph()
    nodes = {}

    # Load nodes, supporting both Delhi and NCR CSV formats.
    with open(nodes_file, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        node_id_column = (
            "node_id" if "node_id" in (reader.fieldnames or [])
            else "id"
        )

        if node_id_column not in (reader.fieldnames or []):
            raise ValueError(
                f"Unsupported nodes.csv schema. Columns: {reader.fieldnames}"
            )

        for row in reader:
            node_id = str(row[node_id_column])
            lat = float(row["lat"])
            lon = float(row["lon"])

            nodes[node_id] = {
                      "latitude": lat,
                      "longitude": lon,
                      "lat": lat,
                      "lon": lon
     }

            graph.add_city(node_id)

    print(f"Loaded {len(nodes):,} road nodes.")

    loaded_edges = 0
    skipped_edges = 0

    with open(edges_file, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = {
            "source",
            "target",
            "distance_km",
            "cost_inr",
            "speed_kmph",
            "traffic_multiplier"
        }

        missing = required_columns - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"Missing columns in edges.csv: {sorted(missing)}"
            )

        for row in reader:
            try:
                graph.add_route(
                    str(row["source"]),
                    str(row["target"]),
                    float(row["distance_km"]),
                    float(row["cost_inr"]),
                    float(row["speed_kmph"]),
                    float(row["traffic_multiplier"]),
                    False,
                    str(row["road_type"]).strip().lower()
                )
                loaded_edges += 1

            except (ValueError, TypeError, RuntimeError):
                skipped_edges += 1

            if loaded_edges > 0 and loaded_edges % 25000 == 0:
                print(f"Loaded {loaded_edges:,} road segments...")

    print("\nRoad network loading completed.")
    print("--------------------------------")
    print(f"Nodes: {graph.get_city_count():,}")
    print(f"Loaded directed edges: {loaded_edges:,}")
    print(f"Skipped edges: {skipped_edges:,}")
    print("--------------------------------")

    return graph, nodes, loaded_edges
