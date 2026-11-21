
import csv
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order

PROJECT_ROOT = Path(__file__).resolve().parents[2]
NETWORK_DIR = PROJECT_ROOT / "data" / "road_network_ncr"

NODES_FILE = NETWORK_DIR / "nodes.csv"
EDGES_FILE = NETWORK_DIR / "edges.csv"

LOCATIONS = {
    "Connaught Place": (28.6315, 77.2167),
    "Faridabad Sector 15": (28.3960, 77.3100),
}

SEARCH_RADIUS_KM = 5.0


def haversine_km(lat, lon, node_lats, node_lons):
    radius = 6371.0

    lat1, lon1 = np.radians(lat), np.radians(lon)
    lat2, lon2 = np.radians(node_lats), np.radians(node_lons)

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

    nearest = {}

    for name, (lat, lon) in LOCATIONS.items():
        distances = haversine_km(lat, lon, lats, lons)
        nearest[name] = int(np.argmin(distances))

    cp_index = nearest["Connaught Place"]
    faridabad_index = nearest["Faridabad Sector 15"]

    print("Loading directed edges...")

    sources = []
    targets = []
    indegree = np.zeros(len(node_ids), dtype=np.int32)
    outdegree = np.zeros(len(node_ids), dtype=np.int32)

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

    graph = coo_matrix(
        (
            np.ones(len(sources), dtype=np.uint8),
            (sources, targets)
        ),
        shape=(len(node_ids), len(node_ids))
    ).tocsr()

    print("Calculating directed reachability...")

    # Nodes reachable by travelling outward from Connaught Place.
    cp_reachable = breadth_first_order(
        graph,
        cp_index,
        directed=True,
        return_predecessors=False
    )

    cp_reachable_mask = np.zeros(len(node_ids), dtype=bool)
    cp_reachable_mask[cp_reachable] = True

    # Nodes reachable by travelling outward from Faridabad.
    far_reachable = breadth_first_order(
        graph,
        faridabad_index,
        directed=True,
        return_predecessors=False
    )

    far_reachable_mask = np.zeros(len(node_ids), dtype=bool)
    far_reachable_mask[far_reachable] = True

    print("\n========== REACHABILITY ==========")
    print(f"Nodes reachable from CP: {len(cp_reachable):,}")
    print(f"Nodes reachable from Faridabad: {len(far_reachable):,}")

    print(
        "Faridabad reachable from CP:",
        bool(cp_reachable_mask[faridabad_index])
    )

    print(
        "CP reachable from Faridabad:",
        bool(far_reachable_mask[cp_index])
    )

    # Inspect road nodes near Faridabad.
    far_lat, far_lon = LOCATIONS["Faridabad Sector 15"]

    distances = haversine_km(
        far_lat,
        far_lon,
        lats,
        lons
    )

    nearby_indices = np.where(distances <= SEARCH_RADIUS_KM)[0]

    print(
        f"\nRoad nodes within {SEARCH_RADIUS_KM} km "
        f"of Faridabad: {len(nearby_indices):,}"
    )

    reachable_nearby = nearby_indices[
        cp_reachable_mask[nearby_indices]
    ]

    print(
        "Nearby nodes reachable from CP:",
        len(reachable_nearby)
    )

    print("\n========== NEAREST CP-REACHABLE NODES ==========")

    if len(reachable_nearby) == 0:
        print("No CP-reachable road nodes found within search radius.")

    else:
        ordered = reachable_nearby[
            np.argsort(distances[reachable_nearby])
        ]

        for index in ordered[:20]:
            print(
                f"Node: {node_ids[index]} | "
                f"Distance: {distances[index]:.3f} km | "
                f"Lat: {lats[index]:.6f} | "
                f"Lon: {lons[index]:.6f} | "
                f"In: {indegree[index]} | "
                f"Out: {outdegree[index]}"
            )

    print("\n========== NEARBY ROAD NODE SUMMARY ==========")

    ordered_nearby = nearby_indices[
        np.argsort(distances[nearby_indices])
    ]

    for index in ordered_nearby[:20]:
        print(
            f"Node: {node_ids[index]} | "
            f"Distance: {distances[index]:.3f} km | "
            f"CP reachable: {cp_reachable_mask[index]} | "
            f"Faridabad reachable: {far_reachable_mask[index]} | "
            f"In: {indegree[index]} | "
            f"Out: {outdegree[index]}"
        )

    print("\nDiagnostics completed.")


if __name__ == "__main__":
    main()
