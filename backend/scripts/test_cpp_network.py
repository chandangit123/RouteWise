
import sys
from pathlib import Path

# Add project root to Python import path.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.road_network import load_road_network
from backend.app import dijkstra_engine as engine


def main():
    graph, nodes, edge_count = load_road_network()

    print("\nTesting C++ Dijkstra on the real road network...")

    # Select two endpoints from an actual exported road segment.
    import csv

    edges_file = PROJECT_ROOT / "data" / "road_network" / "edges.csv"

    with open(edges_file, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        first_edge = next(reader)

    source = first_edge["source"]
    destination = first_edge["target"]

    result = graph.calculate_optimal_route(
        source,
        destination,
        engine.OptimizationMode.SHORTEST
    )

    print("\nTest route:")
    print("Source:", source)
    print("Destination:", destination)
    print("Route found:", result.found)

    if result.found:
        print("Path:", list(result.path))
        print("Distance (km):", result.total_distance)
        print("Estimated cost (INR):", result.total_cost)
        print("Estimated time (hours):", result.total_time)
    else:
        raise RuntimeError("Dijkstra could not find the test route.")

    print("\nC++ road network test passed!")


if __name__ == "__main__":
    main()
