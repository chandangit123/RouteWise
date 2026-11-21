
import csv
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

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


def haversine_km(lat, lon, node_lats, node_lons):
    radius = 6371.0

    lat1 = np.radians(lat)
    lon1 = np.radians(lon)
    lat2 = np.radians(node_lats)
    lon2 = np.radians(node_lons)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    )

    return 2 * radius * np.arcsin(np.sqrt(a))


def main():
    print("Loading nodes...")

    node_ids = []
    lats = []
    lons = []

    with open(NODES_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            node_ids.append(row["id"])
            lats.append(float(row["lat"]))
            lons.append(float(row["lon"]))

    lats = np.asarray(lats)
    lons = np.asarray(lons)

    node_index = {node_id: i for i, node_id in enumerate(node_ids)}
    node_count = len(node_ids)

    print(f"Nodes: {node_count:,}")
    print("\nLoading edges...")

    sources = []
    targets = []
    indegree = np.zeros(node_count, dtype=np.int64)
    outdegree = np.zeros(node_count, dtype=np.int64)

    with open(EDGES_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            source = node_index.get(row["source"])
            target = node_index.get(row["target"])

            if source is None or target is None:
                continue

            sources.append(source)
            targets.append(target)

            outdegree[source] += 1
            indegree[target] += 1

    print(f"Edges: {len(sources):,}")
    print("\nCalculating weakly connected components...")

    matrix = coo_matrix(
        (
            np.ones(len(sources), dtype=np.uint8),
            (sources, targets)
        ),
        shape=(node_count, node_count)
    ).tocsr()

    count, labels = connected_components(
        matrix,
        directed=True,
        connection="weak",
        return_labels=True
    )

    component_sizes = np.bincount(labels)

    print(f"Weak components: {count:,}")

    nearest_nodes = {}

    print("\n========== LOCATION DIAGNOSTICS ==========")

    for name, (lat, lon) in LOCATIONS.items():
        distances = haversine_km(lat, lon, lats, lons)
        index = int(np.argmin(distances))

        component = int(labels[index])
        component_size = int(component_sizes[component])

        nearest_nodes[name] = index

        print(f"\n{name}")
        print(f"  Node ID: {node_ids[index]}")
        print(f"  Coordinates: {lats[index]:.7f}, {lons[index]:.7f}")
        print(f"  Snap distance: {distances[index]:.3f} km")
        print(f"  Component ID: {component}")
        print(f"  Component size: {component_size:,}")
        print(f"  Incoming edges: {indegree[index]}")
        print(f"  Outgoing edges: {outdegree[index]}")

    print("\n========== COMPONENT COMPARISON ==========")

    origin_index = nearest_nodes["Connaught Place"]
    origin_component = labels[origin_index]

    for name, index in nearest_nodes.items():
        same_component = labels[index] == origin_component

        print(
            f"Connaught Place -> {name:25} "
            f"{'SAME WEAK COMPONENT' if same_component else 'DIFFERENT COMPONENT'}"
        )

    print("\n========== FARIDABAD REVERSE CHECK ==========")
    faridabad_index = nearest_nodes["Faridabad Sector 15"]

    print(
        "Faridabad and Connaught Place share weak component:",
        labels[faridabad_index] == origin_component
    )

    print("\nDiagnostics completed.")


if __name__ == "__main__":
    main()
