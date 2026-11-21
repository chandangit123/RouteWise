
#include "Graph.h"

#include <iostream>
#include <string>
#include <chrono>

using namespace std;
using namespace chrono;

int main() {

    Graph graph;

    const int N = 10000;

    cout << "\nBuilding transportation network...\n";

    auto start = high_resolution_clock::now();

    // Generate 10,000 cities and their connections
    for (int i = 0; i < N; i++) {

        string city = "City" + to_string(i);

        graph.addCity(city);

        // Connect to previous city
        if (i > 0) {

            graph.addRoute(
                "City" + to_string(i - 1),
                city,
                10,       // Distance
                100,      // Cost
                80,       // Speed
                1.0       // Traffic
            );
        }

        // Add additional connections
        if (i > 1) {

            graph.addRoute(
                "City" + to_string(i - 2),
                city,
                25,
                150,
                80,
                1.0
            );
        }
    }

    auto built = high_resolution_clock::now();

    cout << "Network created successfully!\n";
    cout << "Total cities: " << graph.getCityCount() << "\n";

    // Execute Dijkstra
    RouteResult result = graph.calculateOptimalRoute(
        "City0",
        "City9999",
        OptimizationMode::SHORTEST
    );

    auto finished = high_resolution_clock::now();

    // Calculate execution times
    double buildTime =
        duration<double, milli>(built - start).count();

    double searchTime =
        duration<double, milli>(finished - built).count();

    // Display benchmark results
    cout << "\n========== PERFORMANCE BENCHMARK ==========\n";

    cout << "\nCities: " << N;

    cout << "\nGraph construction time: "
         << buildTime << " ms";

    cout << "\nDijkstra execution time: "
         << searchTime << " ms";

    cout << "\nRoute found: "
         << (result.found ? "Yes" : "No");

    if (result.found) {

        cout << "\nOptimal distance: "
             << result.totalDistance << " km";

        cout << "\nNumber of cities in optimal path: "
             << result.path.size();

        cout << "\nCities processed by Dijkstra: "
             << result.traversalOrder.size();
    }

    cout << "\n\n============================================\n";

    return 0;
}
