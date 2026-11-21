
from pathlib import Path

from backend.app.road_network import load_road_network
from backend.app import dijkstra_engine as engine

ROOT = Path(__file__).resolve().parents[2]
NCR_DIR = ROOT / "data" / "road_network_ncr"

SOURCE = "249783302"

CANDIDATES = [
    ("7034876853", 0.169),
    ("9867402098", 0.177),
    ("7034879099", 0.185),
    ("7034876813", 0.189),
    ("7034879108", 0.242),
]

print("Loading NCR road network into C++...")
graph, nodes, edge_count = load_road_network(NCR_DIR)

print(f"\nLoaded nodes: {graph.get_city_count():,}")
print(f"Loaded directed edges: {edge_count:,}")

print("\n========== NCR DIJKSTRA TEST ==========")

for node_id, snap_distance in CANDIDATES:
    print(f"\nDestination candidate: {node_id}")
    print(f"Snap distance: {snap_distance:.3f} km")

    result = graph.calculate_optimal_route(
        SOURCE,
        node_id,
        engine.OptimizationMode.SHORTEST
    )

    if result.found:
        print("Route found: YES")
        print(f"Road distance: {result.total_distance:.2f} km")
        print(f"Estimated cost: Rs. {result.total_cost:.2f}")
        print(f"Estimated time: {result.total_time * 60:.2f} minutes")
        print(f"Road nodes: {len(result.path)}")
    else:
        print("Route found: NO")

print("\n========== COMPLETE ==========")
