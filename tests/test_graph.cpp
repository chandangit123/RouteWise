
#include "Graph.h"

#include <iostream>
#include <cassert>
#include <cmath>

using namespace std;

bool approximatelyEqual(double a, double b) {
    return abs(a - b) < 0.01;
}

void testShortestRoute() {

    Graph graph;

    graph.addRoute("Delhi", "Jaipur", 280, 500, 80, 1.2);
    graph.addRoute("Jaipur", "Mumbai", 1150, 1800, 85, 1.4);
    graph.addRoute("Delhi", "Lucknow", 550, 900, 90, 1.3);
    graph.addRoute("Lucknow", "Mumbai", 1350, 1600, 90, 1.2);

    RouteResult result = graph.calculateOptimalRoute(
        "Delhi", "Mumbai", OptimizationMode::SHORTEST
    );

    assert(result.found);
    assert(approximatelyEqual(result.totalDistance, 1430));

    assert(result.path.size() == 3);
    assert(result.path[0] == "Delhi");
    assert(result.path[1] == "Jaipur");
    assert(result.path[2] == "Mumbai");

    cout << "Shortest route test passed!\n";
}

void testCheapestRoute() {

    Graph graph;

    graph.addRoute("Delhi", "Jaipur", 280, 500, 80, 1.2);
    graph.addRoute("Jaipur", "Mumbai", 1150, 1800, 85, 1.4);

    graph.addRoute("Delhi", "Lucknow", 550, 900, 90, 1.3);
    graph.addRoute("Lucknow", "Mumbai", 1350, 100, 90, 1.2);

    RouteResult result = graph.calculateOptimalRoute(
        "Delhi", "Mumbai", OptimizationMode::CHEAPEST
    );

    assert(result.found);
    assert(approximatelyEqual(result.totalCost, 1000));

    cout << "Cheapest route test passed!\n";
}

void testFastestRoute() {

    Graph graph;

    graph.addRoute("Delhi", "Jaipur", 100, 500, 100, 1.0);
    graph.addRoute("Jaipur", "Mumbai", 100, 500, 100, 1.0);

    graph.addRoute("Delhi", "Mumbai", 300, 100, 100, 1.0);

    RouteResult result = graph.calculateOptimalRoute(
        "Delhi", "Mumbai", OptimizationMode::FASTEST
    );

    assert(result.found);
    assert(approximatelyEqual(result.totalTime, 2.0));

    cout << "Fastest route test passed!\n";
}

void testDirectConnection() {

    Graph graph;

    graph.addRoute("Delhi", "Jaipur", 280, 500, 80, 1.2);
    graph.addRoute("Jaipur", "Mumbai", 1150, 1800, 85, 1.4);

    assert(graph.hasDirectConnection("Delhi", "Jaipur"));
    assert(!graph.hasDirectConnection("Delhi", "Mumbai"));

    cout << "Direct connection test passed!\n";
}

void testUnreachableDestination() {

    Graph graph;

    graph.addRoute("Delhi", "Jaipur", 280, 500, 80, 1.2);

    graph.addCity("Mumbai");

    RouteResult result = graph.calculateOptimalRoute(
        "Delhi", "Mumbai", OptimizationMode::SHORTEST
    );

    assert(!result.found);

    cout << "Unreachable destination test passed!\n";
}

void testSameCity() {

    Graph graph;

    graph.addCity("Delhi");

    RouteResult result = graph.calculateOptimalRoute(
        "Delhi", "Delhi", OptimizationMode::SHORTEST
    );

    assert(result.found);
    assert(approximatelyEqual(result.totalDistance, 0));
    assert(result.path.size() == 1);

    cout << "Same city test passed!\n";
}

int main() {

    cout << "\nRunning Dijkstra Travel Planner Tests\n\n";

    testShortestRoute();
    testCheapestRoute();
    testFastestRoute();
    testDirectConnection();
    testUnreachableDestination();
    testSameCity();

    cout << "\nAll tests passed successfully!\n";

    return 0;
}
