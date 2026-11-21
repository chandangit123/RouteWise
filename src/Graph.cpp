#include <unordered_set>
#include <iostream>
#include <queue>
#include <limits>
#include <algorithm>
#include <cmath>
#include <unordered_map>
#include <vector>
#include <string>

#include "Graph.h"

using namespace std;

// =========================================================
// ADD CITY
// =========================================================

void Graph::addCity(const string& city) {

    if (city.empty()) {
        cout << "\nInvalid city name!\n";
        return;
    }

    if (adjList.find(city) != adjList.end()) {
        cout << "\nCity already exists!\n";
        return;
    }

    adjList[city] = vector<Route>();

   // cout << "\nCity added successfully: " << city << "\n";
}

// =========================================================
// ADD ROUTE
// =========================================================


void Graph::addRoute(
    const string& source,
    const string& destination,
    double distance,
    double cost,
    double speed,
    double traffic,
    bool bidirectional,
    const string& roadType
) {

    // Validate city names
    if (source.empty() || destination.empty()) {
        cout << "\nInvalid city name!\n";
        return;
    }

    // Validate numerical parameters
    if (!std::isfinite(distance) ||
        !std::isfinite(cost) ||
        !std::isfinite(speed) ||
        !std::isfinite(traffic) ||
        distance <= 0 ||
        cost < 0 ||
        speed <= 0 ||
        traffic < 1.0) {

        cout << "\nInvalid route parameters!\n";
        return;
    }

    // Automatically register cities if they don't exist
    adjList[source];
    adjList[destination];

    // Create forward route
    Route forwardRoute;

    forwardRoute.destination = destination;
    forwardRoute.distanceKm = distance;
    forwardRoute.cost = cost;
    forwardRoute.speedKmph = speed;
    forwardRoute.trafficMultiplier = traffic;
    forwardRoute.roadType = roadType;

    adjList[source].push_back(forwardRoute);

    // Create reverse route if bidirectional
    if (bidirectional) {

        Route reverseRoute;

        reverseRoute.destination = source;
        reverseRoute.distanceKm = distance;
        reverseRoute.cost = cost;
        reverseRoute.speedKmph = speed;
        reverseRoute.trafficMultiplier = traffic;
        reverseRoute.roadType = roadType;
        adjList[destination].push_back(reverseRoute);
    }

    //cout << "\nRoute added successfully!\n";
}


// =========================================================
// DISPLAY ALL CONNECTIONS
// =========================================================

void Graph::displayConnections() const {

    if (adjList.empty()) {
        cout << "\nNo cities available!\n";
        return;
    }

    cout << "\n========== CITY CONNECTIONS ==========\n";

    for (unordered_map<string, vector<Route>>::const_iterator it =
             adjList.begin();
         it != adjList.end();
         ++it) {

        cout << "\nCity: " << it->first << "\n";

        if (it->second.empty()) {
            cout << "  No connections available.\n";
            continue;
        }

        for (const Route& route : it->second) {

            cout << "  -> " << route.destination
                 << " | Distance: " << route.distanceKm << " km"
                 << " | Cost: Rs. " << route.cost
                 << " | Speed: " << route.speedKmph << " km/h"
                 << " | Traffic: " << route.trafficMultiplier
                 << "x\n";
        }
    }

    cout << "\n======================================\n";
}

// =========================================================
// GET CITY COUNT
// =========================================================

int Graph::getCityCount() const {
    return static_cast<int>(adjList.size());
}

// =========================================================
// FILTER REACHABLE DESTINATION CANDIDATES
// =========================================================

vector<string> Graph::filterReachableCandidates(
    const string& source,
    const vector<string>& candidates
) const {

    vector<string> reachableCandidates;

    // Validate source
    if (adjList.find(source) == adjList.end() ||
        candidates.empty()) {
        return reachableCandidates;
    }

    // Store candidate nodes for fast lookup
    unordered_set<string> candidateSet(
        candidates.begin(),
        candidates.end()
    );

    unordered_set<string> matchedCandidates;
    unordered_set<string> visited;

    queue<string> bfsQueue;

    visited.insert(source);
    bfsQueue.push(source);

    // Directed BFS: follows only existing outgoing edges
    while (!bfsQueue.empty() &&
           matchedCandidates.size() < candidateSet.size()) {

        string current = bfsQueue.front();
        bfsQueue.pop();

        // Check whether current node is a destination candidate
        if (candidateSet.find(current) != candidateSet.end()) {
            matchedCandidates.insert(current);
        }

        const vector<Route>& routes = adjList.at(current);

        for (const Route& route : routes) {

            const string& next = route.destination;

            if (visited.insert(next).second) {
                bfsQueue.push(next);
            }
        }
    }

    // Preserve the original candidate distance order
    for (const string& candidate : candidates) {

        if (matchedCandidates.find(candidate) !=
            matchedCandidates.end()) {

            reachableCandidates.push_back(candidate);
        }
    }

    return reachableCandidates;
}

// =========================================================
// CALCULATE ROUTE WEIGHT
// =========================================================

double Graph::calculateWeight(
    const Route& route,
    OptimizationMode mode
) const {

    switch (mode) {

        case OptimizationMode::SHORTEST:
            return route.distanceKm;

        case OptimizationMode::CHEAPEST:
            return route.cost;

        case OptimizationMode::FASTEST:
            return (route.distanceKm / route.speedKmph)
                   * route.trafficMultiplier;

        default:
            return route.distanceKm;
    }
}

// =========================================================
// SHORTEST PATH WRAPPER
// =========================================================

void Graph::findShortestPath(
    const string& source,
    const string& destination
) {

    findOptimalRoute(
        source,
        destination,
        OptimizationMode::SHORTEST
    );
}

// =========================================================
// FIND OPTIMAL ROUTE
// =========================================================

void Graph::findOptimalRoute(
    const string& source,
    const string& destination,
    OptimizationMode mode
) {

    RouteResult result = calculateOptimalRoute(
        source,
        destination,
        mode
    );

    if (!result.found) {

        cout << "\nNo route found between "
             << source << " and " << destination << ".\n";

        return;
    }

    cout << "\n========== OPTIMAL ROUTE ==========\n";

    cout << "Route: ";

    for (size_t i = 0; i < result.path.size(); i++) {

        cout << result.path[i];

        if (i + 1 < result.path.size()) {
            cout << " -> ";
        }
    }

    cout << "\nTotal Distance: "
         << result.totalDistance << " km";

    cout << "\nTotal Cost: Rs. "
         << result.totalCost;

    cout << "\nEstimated Travel Time: "
         << result.totalTime << " hours";

    cout << "\nOptimization Weight: "
         << result.totalWeight;

    cout << "\n===================================\n";
}

// =========================================================
// UPDATE TRAFFIC
// =========================================================

void Graph::updateTraffic(
    const string& source,
    const string& destination,
    double newTrafficMultiplier
) {

    if (!std::isfinite(newTrafficMultiplier) ||
        newTrafficMultiplier < 1.0) {

        cout << "\nInvalid traffic multiplier!\n";
        return;
    }

    if (adjList.find(source) == adjList.end() ||
        adjList.find(destination) == adjList.end()) {

        cout << "\nSource or destination city does not exist!\n";
        return;
    }

    bool updated = false;

    for (Route& route : adjList[source]) {

        if (route.destination == destination) {

            route.trafficMultiplier = newTrafficMultiplier;
            updated = true;
        }
    }

    // Update reverse routes if they exist
    for (Route& route : adjList[destination]) {

        if (route.destination == source) {
            route.trafficMultiplier = newTrafficMultiplier;
        }
    }

    if (updated) {
        cout << "\nTraffic updated successfully!\n";
    }
    else {
        cout << "\nNo direct route exists between these cities!\n";
    }
}
void Graph::updateAllTraffic(double newTrafficMultiplier) {
    if (newTrafficMultiplier < 1.0) {
        throw invalid_argument("Traffic multiplier must be >= 1.0");
    }

    for (auto& [source, routes] : adjList) {
        for (auto& route : routes) {
            route.trafficMultiplier = newTrafficMultiplier;
        }
    }
}

void Graph::updateTrafficByRoadType(
    const unordered_map<string, double>& trafficMultipliers
) {
    // Validate all multipliers before updating the graph.
    for (const auto& [roadType, multiplier] : trafficMultipliers) {
        if (!std::isfinite(multiplier) || multiplier < 1.0) {
            throw invalid_argument(
                "Traffic multipliers must be finite and >= 1.0"
            );
        }
    }

    // Apply the multiplier corresponding to each road type.
    for (auto& [source, routes] : adjList) {
        for (auto& route : routes) {
            auto it = trafficMultipliers.find(route.roadType);

            if (it != trafficMultipliers.end()) {
                route.trafficMultiplier = it->second;
            }
            else {
                auto defaultIt = trafficMultipliers.find("default");

                if (defaultIt != trafficMultipliers.end()) {
                    route.trafficMultiplier = defaultIt->second;
                }
                else {
                    route.trafficMultiplier = 1.0;
                }
            }
        }
    }
}
// =========================================================
// CHECK DIRECT CONNECTION
// =========================================================

bool Graph::hasDirectConnection(
    const string& source,
    const string& destination
) const {

    if (adjList.find(source) == adjList.end()) {
        return false;
    }

    const vector<Route>& routes = adjList.at(source);

    for (const Route& route : routes) {

        if (route.destination == destination) {
            return true;
        }
    }

    return false;
}

// =========================================================
// DISPLAY DIRECT CONNECTION
// =========================================================

void Graph::displayDirectConnection(
    const string& source,
    const string& destination
) const {

    if (!hasDirectConnection(source, destination)) {

        cout << "\nNo direct connection exists between "
             << source << " and " << destination << ".\n";

        return;
    }

    cout << "\nDirect connection exists between "
         << source << " and " << destination << ".\n";

    const vector<Route>& routes = adjList.at(source);

    for (const Route& route : routes) {

        if (route.destination == destination) {

            cout << "Distance: " << route.distanceKm << " km\n";
            cout << "Cost: Rs. " << route.cost << "\n";
            cout << "Speed: " << route.speedKmph << " km/h\n";
            cout << "Traffic: " << route.trafficMultiplier << "x\n";

            break;
        }
    }
}

// =========================================================
// DIJKSTRA'S OPTIMAL ROUTE ALGORITHM
// =========================================================

RouteResult Graph::calculateOptimalRoute(
    const string& source,
    const string& destination,
    OptimizationMode mode
) {

    RouteResult result;

    if (adjList.find(source) == adjList.end() ||
        adjList.find(destination) == adjList.end()) {

        return result;
    }

    if (source == destination) {

        result.found = true;
        result.path.push_back(source);

        return result;
    }

    typedef pair<double, string> QueueNode;

    priority_queue<
        QueueNode,
        vector<QueueNode>,
        greater<QueueNode>
    > pq;

    unordered_map<string, double> distances;
    unordered_map<string, string> parent;
    unordered_map<string, Route> parentRoute;

    const double INF = numeric_limits<double>::max();

    for (unordered_map<string, vector<Route>>::const_iterator it =
             adjList.begin();
         it != adjList.end();
         ++it) {

        distances[it->first] = INF;
    }

    distances[source] = 0.0;

    pq.push(make_pair(0.0, source));

    // Dijkstra's algorithm
    while (!pq.empty()) {

        QueueNode current = pq.top();
        pq.pop();

        double currentDistance = current.first;
        string currentCity = current.second;

        if (currentDistance > distances[currentCity]) {
            continue;
        }

        result.traversalOrder.push_back(currentCity);

        if (currentCity == destination) {
            break;
        }

        const vector<Route>& routes = adjList.at(currentCity);

        for (const Route& route : routes) {

            double weight = calculateWeight(route, mode);

            if (!std::isfinite(weight) || weight < 0) {
                continue;
            }

            // Avoid floating-point overflow
            if (currentDistance > INF - weight) {
                continue;
            }

            double newDistance = currentDistance + weight;

            if (newDistance < distances[route.destination]) {

                distances[route.destination] = newDistance;

                parent[route.destination] = currentCity;

                parentRoute[route.destination] = route;

                pq.push(
                    make_pair(newDistance, route.destination)
                );
            }
        }
    }

    if (distances[destination] == INF) {
        return result;
    }

    // Reconstruct the optimal path
    vector<string> reversePath;

    string current = destination;

    while (current != source) {

        reversePath.push_back(current);

        if (parent.find(current) == parent.end()) {
            return RouteResult();
        }

        current = parent[current];
    }

    reversePath.push_back(source);

    reverse(reversePath.begin(), reversePath.end());

    result.path = reversePath;

    // Calculate route statistics
    for (size_t i = 1; i < result.path.size(); i++) {

        string nextCity = result.path[i];

        if (parentRoute.find(nextCity) == parentRoute.end()) {
            return RouteResult();
        }

        const Route& route = parentRoute[nextCity];

        result.totalDistance += route.distanceKm;
        result.totalCost += route.cost;

        result.totalTime +=
            (route.distanceKm / route.speedKmph)
            * route.trafficMultiplier;
    }

    result.totalWeight = distances[destination];

    result.found = true;

    return result;
}
