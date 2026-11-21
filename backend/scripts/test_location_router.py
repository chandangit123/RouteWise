
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.location_router import RealRoadRouter


def main():
    router = RealRoadRouter()

    # Connaught Place, New Delhi
    source = {
        "name": "Connaught Place",
        "latitude": 28.6315,
        "longitude": 77.2167
    }

    # India Gate, New Delhi
    destination = {
        "name": "India Gate",
        "latitude": 28.6129,
        "longitude": 77.2295
    }

    print("\nFinding nearest road nodes...")

    source_node = router.find_nearest_node(
        source["latitude"],
        source["longitude"]
    )

    destination_node = router.find_nearest_node(
        destination["latitude"],
        destination["longitude"]
    )

    print("\nSource:", source["name"])
    print("Nearest node:", source_node["node_id"])
    print("Snap distance:", round(source_node["snap_distance_km"], 3), "km")

    print("\nDestination:", destination["name"])
    print("Nearest node:", destination_node["node_id"])
    print(
        "Snap distance:",
        round(destination_node["snap_distance_km"], 3),
        "km"
    )

    print("\nCalculating three route options...")

    results = router.compare_routes(source, destination)

    for mode, result in results.items():
        print(f"\n--- {mode.upper()} ROUTE ---")

        if not result["found"]:
            print("No route found.")
            continue

        print("Road nodes:", result["number_of_road_nodes"])
        print("Distance:", round(result["total_distance_km"], 3), "km")
        print("Estimated cost: ₹", round(result["estimated_cost_inr"], 2))
        print(
            "Estimated time:",
            round(result["estimated_time_hours"] * 60, 2),
            "minutes"
        )

        print("Path preview:", result["path"][:10])

    if not any(result["found"] for result in results.values()):
        raise RuntimeError("No route could be calculated.")

    print("\nLocation-based Dijkstra test completed!")


if __name__ == "__main__":
    main()
