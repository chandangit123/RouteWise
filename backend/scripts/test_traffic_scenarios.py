from backend.app import dijkstra_engine as engine

graph = engine.Graph()

# Create a small directed test network.
graph.add_route("A", "B", 10, 50, 60, 1.0, False, "motorway")
graph.add_route("B", "D", 10, 50, 60, 1.0, False, "primary")
graph.add_route("A", "C", 10, 50, 60, 1.0, False, "residential")
graph.add_route("C", "D", 10, 50, 60, 1.0, False, "residential")

# Calculate fastest route under normal traffic.
normal = graph.calculate_optimal_route(
    "A", "D", engine.OptimizationMode.FASTEST
)

# Apply simulated heavy traffic.
graph.update_traffic_by_road_type({
    "motorway": 1.6,
    "primary": 2.0,
    "residential": 1.1,
    "default": 1.4
})

heavy = graph.calculate_optimal_route(
    "A", "D", engine.OptimizationMode.FASTEST
)

print("Normal route:", normal.path)
print("Normal travel time:", normal.total_time)

print("\nHeavy traffic route:", heavy.path)
print("Heavy traffic travel time:", heavy.total_time)

assert normal.found
assert heavy.found
assert normal.path != heavy.path

print("\nTraffic scenario test passed!")