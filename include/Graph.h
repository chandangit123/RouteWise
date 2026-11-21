
#ifndef GRAPH_H
#define GRAPH_H

#include <iostream>
#include <string>
#include <vector>
#include <unordered_map>

using namespace std;

struct Route {
    string destination;
    double distanceKm;
    double cost;
    double speedKmph;
    double trafficMultiplier;
    string roadType;
};

enum class OptimizationMode {
    SHORTEST,
    CHEAPEST,
    FASTEST
};

struct RouteResult {
    bool found = false;

    vector<string> path;

    double totalWeight = 0;
    double totalDistance = 0;
    double totalCost = 0;
    double totalTime = 0;

    vector<string> traversalOrder;
};

class Graph {
private:
    unordered_map<string, vector<Route>> adjList;

public:
    // Add a city
    void addCity(const string& city);

    // Add a route
    void addRoute(
    const string& source,
    const string& destination,
    double distance,
    double cost,
    double speed,
    double traffic,
    bool bidirectional = true,
    const string& roadType = "unknown"
);

    void displayConnections() const;

    // Shortest path wrapper
    void findShortestPath(
        const string& source,
        const string& destination
    );

    // Calculate route weight
    double calculateWeight(
        const Route& route,
        OptimizationMode mode
    ) const;

    // Find shortest, cheapest or fastest route
    void findOptimalRoute(
        const string& source,
        const string& destination,
        OptimizationMode mode
    );

    // Update traffic on a specific route
    void updateTraffic(
        const string& source,
        const string& destination,
        double newTrafficMultiplier
    );

    // Update traffic across all routes
    void updateAllTraffic(double newTrafficMultiplier);
    void updateTrafficByRoadType(
    const unordered_map<string, double>& trafficMultipliers
);
    // Check whether a direct connection exists
    bool hasDirectConnection(
        const string& source,
        const string& destination
    ) const;

    // Display direct connection details
    void displayDirectConnection(
        const string& source,
        const string& destination
    ) const;

    // Return optimal route result
    RouteResult calculateOptimalRoute(
        const string& source,
        const string& destination,
        OptimizationMode mode
    );

    // Filter reachable destination candidates
    vector<string> filterReachableCandidates(
        const string& source,
        const vector<string>& candidates
    ) const;

    // Return total number of cities
    int getCityCount() const;
};

#endif
