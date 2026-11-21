
import sys
from pathlib import Path

# Resolve the app directory relative to this file
APP_DIR = Path(__file__).resolve().parent / "app"

if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))



def main():
    print("\n========== C++ ENGINE TEST ==========")

    # Create graph
    graph = engine.Graph()

    # Add routes
    graph.add_route("Delhi", "Jaipur", 280, 500, 80, 1.2)
    graph.add_route("Jaipur", "Mumbai", 1150, 1800, 85, 1.4)
    graph.add_route("Delhi", "Lucknow", 550, 900, 90, 1.3)
    graph.add_route("Lucknow", "Mumbai", 1350, 1600, 90, 1.2)

    # Calculate shortest route
    result = graph.calculate_optimal_route(
        "Delhi",
        "Mumbai",
        engine.OptimizationMode.SHORTEST
    )

    # Display results
    print("Route found:", result.found)

    if result.found:
        print("Path:", " -> ".join(result.path))
        print("Distance:", result.total_distance, "km")
        print("Cost:", result.total_cost)
        print("Travel time:", result.total_time, "hours")
    else:
        print("ERROR: No route found.")
        print("Check C++ graph initialization and route insertion.")

    print("\n=====================================")


if __name__ == "__main__":
    main()
