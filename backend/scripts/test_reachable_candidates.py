
from backend.app.dijkstra_engine import Graph
graph = Graph()

# Directed connections: A -> B -> C
# D -> C is a separate incoming connection.
graph.add_route("A", "B", 1, 10, 30, 1, False)
graph.add_route("B", "C", 1, 10, 30, 1, False)
graph.add_route("D", "C", 1, 10, 30, 1, False)

candidates = ["D", "C", "B", "UNKNOWN"]

reachable = graph.filter_reachable_candidates("A", candidates)

print("Original candidates:", candidates)
print("Reachable candidates:", reachable)

assert reachable == ["C", "B"]

print("Reachability test passed!")
