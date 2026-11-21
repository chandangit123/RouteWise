
import csv
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

PROJECT_ROOT = Path(__file__).resolve().parents[2]
NETWORK_DIR = PROJECT_ROOT / "data" / "road_network_ncr"

NODES_FILE = NETWORK_DIR / "nodes.csv"
EDGES_FILE = NETWORK_DIR / "edges.csv"

MAX_SNAP_DISTANCE_KM = 2.5

TEST_LOCATIONS = {
    "Connaught Place": (28.6315, 77.2167),
    "India Gate": (28.6129, 77.2295),
    "IGI Airport": (28.5562, 77.1000),
    "Gurugram Cyber Hub": (28.4950, 77.0890),
    "Noida Sector 18": (28.5708, 77.3261),
    "Faridabad Sector 15": (28.3960, 77.3100),
}


def haversine_km(lat1, lon1, lat2, lon2):
    radius = 6371.0

    lat1 = np.radians(lat1)
    lon1 = np.radians(lon1)
    lat2 = np.radians(lat2)
    lon2 = np.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    )

    return 2 * radius * np.arcsin(np.sqrt(a))


def main():
    print("========== NCR NETWORK VALIDATION ==========")

    if not NODES_FILE.exists() or not EDGES_FILE.exists():
        raise FileNotFoundError("NCR CSV files are missing.")

    # Load node coordinates and build ID-to-index mapping.
    print("\nLoading node coordinates...")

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
    node_index = {node_id: i for i, node_id in enumerate(node_ids)}

    print(f"Nodes loaded: {len(node_ids):,}")

    # Geographic coverage checks.
    print("\n========== LOCATION COVERAGE ==========")

    for name, (lat, lon) in TEST_LOCATIONS.items():
        distances = np.asarray([
            haversine_km(lat, lon, coordinates[:, 0], coordinates[:, 1])
        ]).flatten()

        nearest_index = int(np.argmin(distances))
        nearest_distance = float(distances[nearest_index])

        status = (
            "SUPPORTED"
            if nearest_distance <= MAX_SNAP_DISTANCE_KM
            else "OUTSIDE COVERAGE"
        )

        print(
            f"{name:25} "
            f"{nearest_distance:7.3f} km  "
            f"{status}"
        )

    # Validate edges and prepare sparse connectivity matrix.
    print("\n========== EDGE VALIDATION ==========")

    sources = []
    targets = []

    invalid_edges = 0
    missing_geometry = 0
    invalid_distance = 0
    self_loops = 0

    with open(EDGES_FILE, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            source = node_index.get(row["source"])
            target = node_index.get(row["target"])

            if source is None or target is None:
                invalid_edges += 1
                continue

            try:
                distance = float(row["distance_km"])
                if not np.isfinite(distance) or distance <= 0:
                    invalid_distance += 1
            except (ValueError, TypeError):
                invalid_distance += 1

            if not row["geometry_json"]:
                missing_geometry += 1

            if source == target:
                self_loops += 1

            sources.append(source)
            targets.append(target)

    print(f"Valid edge endpoints: {len(sources):,}")
    print(f"Invalid edge endpoints: {invalid_edges:,}")
    print(f"Invalid distances: {invalid_distance:,}")
    print(f"Missing geometries: {missing_geometry:,}")
    print(f"Self-loops: {self_loops:,}")

    # Weak connectivity: direction is ignored only for this diagnostic.
    print("\n========== CONNECTIVITY ANALYSIS ==========")

    matrix = coo_matrix(
        (
            np.ones(len(sources), dtype=np.uint8),
            (sources, targets)
        ),
        shape=(len(node_ids), len(node_ids))
    ).tocsr()

    component_count, labels = connected_components(
        matrix,
        directed=True,
        connection="weak",
        return_labels=True
    )

    component_sizes = np.bincount(labels)
    largest_components = np.sort(component_sizes)[::-1]

    print(f"Weakly connected components: {component_count:,}")
    print(f"Largest component: {largest_components[0]:,} nodes")

    print("\nTop 10 component sizes:")
    for size in largest_components[:10]:
        print(f"  {size:,}")

    print("\n========== VALIDATION SUMMARY ==========")

    if (
        invalid_edges == 0
        and invalid_distance == 0
        and missing_geometry == 0
    ):
        print("Basic data integrity: PASSED")
    else:
        print("Basic data integrity: NEEDS ATTENTION")

    print("Validation completed.")


if __name__ == "__main__":
    main()
