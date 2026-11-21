
import csv
import math
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import breadth_first_order

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "road_network_ncr"

CP_NODE = "249783302"
DEST_NODE = "9867402084"
RADIUS_KM = 0.5


def haversine(lat1, lon1, lat2, lon2):
    radius = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)

    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    )
    return 2 * radius * math.asin(math.sqrt(a))


print("Loading nodes...")

nodes = {}
for row in csv.DictReader(open(DATA / "nodes.csv", encoding="utf-8")):
    node_id = row["id"]
    nodes[node_id] = (float(row["lat"]), float(row["lon"]))

node_ids = list(nodes)
node_index = {node_id: i for i, node_id in enumerate(node_ids)}

print("Loading directed edges...")

sources, targets = [], []
for row in csv.DictReader(open(DATA / "edges.csv", encoding="utf-8")):
    u = node_index.get(row["source"])
    v = node_index.get(row["target"])

    if u is not None and v is not None:
        sources.append(u)
        targets.append(v)

graph = csr_matrix(
    (np.ones(len(sources), dtype=np.uint8), (sources, targets)),
    shape=(len(node_ids), len(node_ids))
)

print("Calculating CP reachability...")

cp_index = node_index[CP_NODE]
reachable_order = breadth_first_order(
    graph, cp_index, directed=True, return_predecessors=False
)
reachable = np.zeros(len(node_ids), dtype=bool)
reachable[reachable_order] = True

dest_lat, dest_lon = nodes[DEST_NODE]

print("\n========== REACHABLE CANDIDATES ==========")

candidates = []

for node_id, (lat, lon) in nodes.items():
    distance = haversine(dest_lat, dest_lon, lat, lon)

    if distance <= RADIUS_KM and reachable[node_index[node_id]]:
        candidates.append((distance, node_id, lat, lon))

candidates.sort()

print(f"Reachable nodes within {RADIUS_KM} km: {len(candidates)}")

for distance, node_id, lat, lon in candidates[:20]:
    print(
        f"{node_id:<15} "
        f"{distance:.3f} km "
        f"({lat:.7f}, {lon:.7f})"
    )

print("\n========== LOCAL CONNECTIONS ==========")

nearby_ids = {
    node_id
    for node_id, (lat, lon) in nodes.items()
    if haversine(dest_lat, dest_lon, lat, lon) <= RADIUS_KM
}

candidate_ids = {
    node_id for _, node_id, _, _ in candidates[:10]
}

with open(DATA / "edges.csv", encoding="utf-8") as file:
    reader = csv.DictReader(file)

    for row in reader:
        source = row["source"]
        target = row["target"]

        if source not in candidate_ids and target not in candidate_ids:
            continue

        if source not in nearby_ids and target not in nearby_ids:
            continue

        source_reachable = reachable[node_index[source]]
        target_reachable = reachable[node_index[target]]

        print(
            f"{source} -> {target} | "
            f"CP reachable: {source_reachable} -> {target_reachable} | "
            f"{row['distance_km']} km | "
            f"{row['road_type']}"
        )

print("\n========== COMPLETE ==========")
