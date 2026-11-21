

#include "ReportGenerator.h"

#include <iostream>
#include <fstream>
#include <iomanip>
#include <direct.h>
void ReportGenerator::generateRouteReport(
    const RouteResult& result,
    const string& source,
    const string& destination,
    OptimizationMode mode
) {

    _mkdir("reports");

    if (!result.found) {
        cout << "\nCannot generate report: no route found.\n";
        return;
    }

    string filename;
    string modeName;

    switch (mode) {

        case OptimizationMode::SHORTEST:
            filename = "reports/shortest_route.txt";
            modeName = "Shortest Route";
            break;

        case OptimizationMode::CHEAPEST:
            filename = "reports/cheapest_route.txt";
            modeName = "Cheapest Route";
            break;

        case OptimizationMode::FASTEST:
            filename = "reports/fastest_route.txt";
            modeName = "Fastest Route";
            break;
    }

    ofstream file(filename);

    if (!file.is_open()) {
        cout << "\nUnable to create report file.\n";
        return;
    }

    file << fixed << setprecision(2);

    file << "========================================\n";
    file << "        DIJKSTRA TRAVEL PLANNER\n";
    file << "========================================\n\n";

    file << "Report Type: " << modeName << "\n";
    file << "Source: " << source << "\n";
    file << "Destination: " << destination << "\n\n";

    file << "Optimal Route:\n";

    for (size_t i = 0; i < result.path.size(); i++) {

        file << result.path[i];

        if (i + 1 < result.path.size()) {
            file << " -> ";
        }
    }

    file << "\n\nRoute Statistics\n";

    file << "Total Distance: "
         << result.totalDistance << " km\n";

    file << "Total Cost: Rs. "
         << result.totalCost << "\n";

    file << "Estimated Travel Time: "
         << result.totalTime << " hours\n";

    file << "Optimization Weight: "
         << result.totalWeight << "\n";

    file << "\n========================================\n";

    file.close();

    cout << "\nRoute report generated: " << filename << "\n";
}

void ReportGenerator::generateTraversalReport(
    const RouteResult& result,
    const string& source,
    const string& destination
) {
    _mkdir("reports");

    if (!result.found) {
        cout << "\nCannot generate traversal report.\n";
        return;
    }

    ofstream file("reports/traversal_log.txt");

    if (!file.is_open()) {
        cout << "\nUnable to create traversal report.\n";
        return;
    }

    file << "DIJKSTRA TRAVERSAL REPORT\n";
    file << "Source: " << source << "\n";
    file << "Destination: " << destination << "\n\n";

    file << "Cities processed by the algorithm:\n";

    for (size_t i = 0;
         i < result.traversalOrder.size(); i++) {

        file << i + 1 << ". "
             << result.traversalOrder[i] << "\n";
    }

    file << "\nOptimal route:\n";

    for (size_t i = 0; i < result.path.size(); i++) {

        file << result.path[i];

        if (i + 1 < result.path.size()) {
            file << " -> ";
        }
    }

    file.close();

    cout << "\nTraversal report generated: "
         << "reports/traversal_log.txt\n";
}
