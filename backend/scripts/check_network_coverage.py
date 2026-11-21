
import csv
from pathlib import Path

import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[2]
NODES_FILE = PROJECT_ROOT / "data" / "road_network" / "nodes.csv"

EARTH_RADIUS_KM = 6371.0088

# Representative locations across Delhi NCR
TEST_LOCATIONS = {
    "Connaught Place": (28.6315, 77.2167),
    "India Gate": (28.6129, 77.2295),
    "IGI Airport": (28.5562, 77.1000),
    "Gurugram Cyber Hub": (28.4950, 77.0890),
    "Noida Sector 18": (28.5708, 77.3260),
    "Faridabad Sector 15": (28.3960, 77.3140),
}


def main():
    print("Reading road-network nodes...")

    node_ids = []
    latitudes = []
    longitudes = []

    with open(NODES_FILE, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            node_ids.append(row["node_id"])
            latitudes.append(float(row["latitude"]))
            longitudes.append(float(row["longitude"]))

    latitudes = np.radians(np.array(latitudes))
    longitudes = np.radians(np.array(longitudes))

    print("\nCurrent network coverage")
    print("--------------------------------")
    print("Total nodes:", len(node_ids))
    print("Latitude:", np.degrees(latitudes).min(), "to", np.degrees(latitudes).max())
    print("Longitude:", np.degrees(longitudes).min(), "to", np.degrees(longitudes).max())

    print("\nLocation coverage check")
    print("--------------------------------")

    for name, (latitude, longitude) in TEST_LOCATIONS.items():
        lat_rad = np.radians(latitude)
        lon_rad = np.radians(longitude)

        delta_lat = latitudes - lat_rad
        delta_lon = longitudes - lon_rad

        a = (
            np.sin(delta_lat / 2) ** 2
            + np.cos(lat_rad)
            * np.cos(latitudes)
            * np.sin(delta_lon / 2) ** 2
        )

        distances = (
            2 * EARTH_RADIUS_KM
            * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
        )

        nearest_index = int(np.argmin(distances))
        nearest_distance = float(distances[nearest_index])

        status = (
            "SUPPORTED"
            if nearest_distance <= 2.5
            else "OUTSIDE CURRENT COVERAGE"
        )

        print(f"\n{name}")
        print("Nearest road node:", node_ids[nearest_index])
        print("Distance:", round(nearest_distance, 2), "km")
        print("Status:", status)


if __name__ == "__main__":
    main()
