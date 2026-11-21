
import csv
import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order

PROJECT_ROOT = Path(__file__).resolve().parents[2]
NETWORK_DIR = PROJECT_ROOT / "data" / "road_network_ncr"

NODES_FILE = NETWORK_DIR / "nodes.csv"
EDGES_FILE = NETWORK_DIR / "edges.csv"

CP_NODE = "249783302"
FARIDABAD_NODE = "9867402084"

RADIUS_KM = 0.5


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


def main():
    print("Loading nodes...")

    nodes = {}
    node_ids = []
    coordinates = []

    with open(NODES_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            node_id = row["id"]
            lat = float(row["lat"])
            lon = float(row["lon"])

            nodes[node_id] = (lat, lon)
            node_ids.append(node_id)
            coordinates.append((lat, lon))

    coordinates = np.asarray(coordinates)
    node_index = {node_id: i for i, node_id in enumerate(node_ids)}

    print("Loading directed edges...")

    edges = []
    sources = []
    targets = []

    with open(EDGES_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            source = row["source"]
            target = row["target"]

            if source not in node_index or target not in node_index:
                continue

            edges.append(row)
            sources.append(node_index[source])
            targets.append(node_index[target])

    graph = coo_matrix(
        (
            np.ones(len(sources), dtype=np.uint8),
            (sources, targets)
        ),
        shape=(len(node_ids), len(node_ids))
    ).tocsr()

    cp_index = node_index[CP_NODE]

    reachable = breadth_first_order(
        graph,
        cp_index,
        directed=True,
        return_predecessors=False
    )

    reachable_mask = np.zeros(len(node_ids), dtype=bool)
    reachable_mask[reachable] = True

    far_lat, far_lon = nodes[FARIDABAD_NODE]

    print("\n========== DESTINATION ==========")
    print("Node:", FARIDABAD_NODE)
    print("Coordinates:", far_lat, far_lon)
    print("Reachable from CP:", reachable_mask[node_index[FARIDABAD_NODE]])

    print(f"\n========== NODES WITHIN {RADIUS_KM} KM ==========")

    nearby = {}

    for node_id, (lat, lon) in nodes.items():
        distance = haversine_km(far_lat, far_lon, lat, lon)

        if distance <= RADIUS_KM:
            nearby[node_id] = {
                "distance": distance,
                "reachable": bool(reachable_mask[node_index[node_id]])
            }

    print(f"Nearby nodes: {len(nearby):,}")

    for node_id, details in sorted(
        nearby.items(),
        key=lambda item: item[1]["distance"]
    )[:30]:
        print(
            f"{node_id:15} "
            f"{details['distance']:.3f} km "
            f"CP reachable={details['reachable']}"
        )

    print("\n========== LOCAL DIRECTED EDGES ==========")

    local_edges = []

    for edge in edges:
        source = edge["source"]
        target = edge["target"]

        if source not in nearby or target not in nearby:
            continue

        local_edges.append(edge)

    print(f"Edges inside local radius: {len(local_edges):,}")

    for edge in local_edges:
        source = edge["source"]
        target = edge["target"]

        source_info = nearby[source]
        target_info = nearby[target]

        if (
            source == FARIDABAD_NODE
            or target == FARIDABAD_NODE
            or source_info["reachable"] != target_info["reachable"]
        ):
            print("\n-----------------------------------")
            print(f"FROM: {source}")
            print(f"TO:   {target}")
            print(f"Source reachable from CP: {source_info['reachable']}")
            print(f"Target reachable from CP: {target_info['reachable']}")
            print(f"Distance: {edge['distance_km']} km")
            print(f"Road type: {edge['road_type']}")
            print(f"Speed: {edge['speed_kmph']} km/h")

            geometry = json.loads(edge["geometry_json"])
            print("Geometry start:", geometry[0])
            print("Geometry end:", geometry[-1])

    print("\n========== COMPLETE ==========")


if __name__ == "__main__":
    main()
