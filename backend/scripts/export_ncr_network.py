
import json
import math
from pathlib import Path

import pandas as pd
from pyrosm import OSM

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NETWORK_DIR = PROJECT_ROOT / "data" / "road_network_ncr"
PBF_FILE = NETWORK_DIR / "northern-zone-261109.osm.pbf"

NODES_FILE = NETWORK_DIR / "nodes.csv"
EDGES_FILE = NETWORK_DIR / "edges.csv"

# Approximate Delhi NCR extraction boundary
WEST = 76.75
SOUTH = 28.35
EAST = 77.55
NORTH = 28.90

ESTIMATED_COST_PER_KM_INR = 8.0
DEFAULT_TRAFFIC_MULTIPLIER = 1.0

# Illustrative fallback speeds in km/h.
HIGHWAY_SPEEDS = {
    "motorway": 80,
    "motorway_link": 40,
    "trunk": 70,
    "trunk_link": 35,
    "primary": 50,
    "primary_link": 30,
    "secondary": 40,
    "secondary_link": 25,
    "tertiary": 35,
    "tertiary_link": 25,
    "residential": 25,
    "unclassified": 25,
    "living_street": 15,
    "service": 15,
    "road": 25,
}


def parse_speed(value, highway):
    """Return a usable speed in km/h."""

    fallback = HIGHWAY_SPEEDS.get(str(highway), 25)

    if value is None or pd.isna(value):
        return float(fallback)

    # OSM maxspeed can contain values such as '50',
    # '50 km/h', '30 mph', or 'signals'.
    try:
        if isinstance(value, (int, float)):
            speed = float(value)
        else:
            text = str(value).strip().lower()

            if ";" in text:
                text = text.split(";")[0].strip()

            number = ""
            for char in text:
                if char.isdigit() or char == ".":
                    number += char
                elif number:
                    break

            if not number:
                return float(fallback)

            speed = float(number)

            if "mph" in text:
                speed *= 1.60934

        if not math.isfinite(speed) or speed <= 0:
            return float(fallback)

        return speed

    except (ValueError, TypeError):
        return float(fallback)


def geometry_to_json(geometry):
    """Convert LineString coordinates to [lon, lat] pairs."""

    if geometry is None or geometry.is_empty:
        return None

    if geometry.geom_type == "LineString":
        coordinates = list(geometry.coords)

    elif geometry.geom_type == "MultiLineString":
        coordinates = []
        for line in geometry.geoms:
            coordinates.extend(list(line.coords))

    else:
        return None

    if len(coordinates) < 2:
        return None

    return json.dumps([
        [float(coord[0]), float(coord[1])]
        for coord in coordinates
    ])


def main():
    print("Starting NCR road-network export...")

    if not PBF_FILE.exists():
        raise FileNotFoundError(f"PBF file not found: {PBF_FILE}")

    NETWORK_DIR.mkdir(parents=True, exist_ok=True)

    print("Reading PBF and extracting driving roads...")

    osm = OSM(
        str(PBF_FILE),
        bounding_box=[WEST, SOUTH, EAST, NORTH],
        keep_metadata=False
    )

    nodes, edges = osm.get_network(
        network_type="driving",
        nodes=True
    )

    print(f"Extracted nodes: {len(nodes):,}")
    print(f"Extracted edges: {len(edges):,}")

    # Keep only the fields needed by the routing engine.
    required_node_columns = {"id", "lat", "lon"}
    if not required_node_columns.issubset(nodes.columns):
        raise ValueError(
            f"Missing node columns: "
            f"{required_node_columns - set(nodes.columns)}"
        )

    required_edge_columns = {"u", "v", "length", "geometry"}
    if not required_edge_columns.issubset(edges.columns):
        raise ValueError(
            f"Missing edge columns: "
            f"{required_edge_columns - set(edges.columns)}"
        )

    print("\nPreparing node data...")

    node_data = nodes[["id", "lat", "lon"]].copy()

    node_data["id"] = node_data["id"].astype(str)
    node_data["lat"] = pd.to_numeric(node_data["lat"], errors="coerce")
    node_data["lon"] = pd.to_numeric(node_data["lon"], errors="coerce")

    node_data = node_data.dropna(subset=["id", "lat", "lon"])
    node_data = node_data.drop_duplicates(subset=["id"])

    valid_node_ids = set(node_data["id"])

    print(f"Valid unique nodes: {len(node_data):,}")

    print("\nPreparing directed road edges...")

    output_edges = []

    for index, edge in edges.iterrows():
        source = str(edge["u"])
        target = str(edge["v"])

        if source not in valid_node_ids or target not in valid_node_ids:
            continue

        try:
            distance_km = float(edge["length"]) / 1000.0
        except (TypeError, ValueError):
            continue

        if not math.isfinite(distance_km) or distance_km <= 0:
            continue

        highway = edge.get("highway")
        speed_kmph = parse_speed(edge.get("maxspeed"), highway)

        geometry_json = geometry_to_json(edge["geometry"])

        if geometry_json is None:
            continue

        output_edges.append({
            "source": source,
            "target": target,
            "distance_km": distance_km,
            "cost_inr": distance_km * ESTIMATED_COST_PER_KM_INR,
            "speed_kmph": speed_kmph,
            "traffic_multiplier": DEFAULT_TRAFFIC_MULTIPLIER,
            "travel_time_seconds": (
                distance_km / speed_kmph
            ) * 3600.0,
            "road_type": str(highway) if highway is not None else "unknown",
            "geometry_json": geometry_json,
        })

        if (index + 1) % 100000 == 0:
            print(f"Processed {index + 1:,} source edges...")

    edge_data = pd.DataFrame(output_edges)

    print("\nWriting CSV files...")

    node_data.to_csv(NODES_FILE, index=False)
    edge_data.to_csv(EDGES_FILE, index=False)

    print("\n========== EXPORT COMPLETE ==========")
    print(f"Nodes exported: {len(node_data):,}")
    print(f"Directed edges exported: {len(edge_data):,}")
    print(f"Nodes file: {NODES_FILE}")
    print(f"Edges file: {EDGES_FILE}")
    print(f"Estimated cost: Rs. {ESTIMATED_COST_PER_KM_INR}/km")
    print("Traffic multiplier: 1.0 (no live traffic data)")
    print("Road directions: preserved from Pyrosm output")


if __name__ == "__main__":
    main()
