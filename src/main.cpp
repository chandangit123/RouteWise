
#include "Graph.h"
#include "ReportGenerator.h"

#include <iostream>
#include <limits>

using namespace std;

void displayMenu() {

    cout << "\n========================================\n";
    cout << "        DIJKSTRA TRAVEL PLANNER\n";
    cout << "========================================\n";

    cout << "1. View Transportation Network\n";
    cout << "2. Find Shortest Route\n";
    cout << "3. Find Cheapest Route\n";
    cout << "4. Find Fastest Route\n";
    cout << "5. Update Traffic Conditions\n";
    cout << "6. Check Direct Connections\n";
    cout << "7. Generate Route Report\n";
    cout << "8. Exit\n";

    cout << "========================================\n";
    cout << "Enter your choice: ";
}

int main() {

    Graph travelNetwork;

    // Sample transportation network

    travelNetwork.addRoute(
        "Delhi", "Jaipur", 280, 500, 80, 1.2
    );

    travelNetwork.addRoute(
        "Delhi", "Lucknow", 550, 900, 90, 1.3
    );

    travelNetwork.addRoute(
        "Jaipur", "Mumbai", 1150, 1800, 85, 1.4
    );

    travelNetwork.addRoute(
        "Lucknow", "Mumbai", 1350, 1600, 90, 1.2
    );

    travelNetwork.addRoute(
        "Jaipur", "Ahmedabad", 660, 950, 85, 1.1
    );

    travelNetwork.addRoute(
        "Ahmedabad", "Mumbai", 530, 800, 90, 1.2
    );

    int choice;

    string source, destination;

    while (true) {

        displayMenu();

        if (!(cin >> choice)) {
            cout << "\nInvalid input. Please enter a number.\n";
            cin.clear();
            cin.ignore(
                numeric_limits<streamsize>::max(), '\n'
            );
            continue;
        }

        switch (choice) {

            case 1:

                travelNetwork.displayConnections();
                break;

            case 2:
            case 3:
            case 4: {

                cout << "\nEnter source city: ";
                cin >> source;

                cout << "Enter destination city: ";
                cin >> destination;

                OptimizationMode mode;

                if (choice == 2)
                    mode = OptimizationMode::SHORTEST;

                else if (choice == 3)
                    mode = OptimizationMode::CHEAPEST;

                else
                    mode = OptimizationMode::FASTEST;

                travelNetwork.findOptimalRoute(
                    source, destination, mode
                );

                break;
            }

            case 5: {

                double multiplier;

                cout << "\nEnter source city: ";
                cin >> source;

                cout << "Enter destination city: ";
                cin >> destination;

                cout << "Enter new traffic multiplier: ";
                cin >> multiplier;

                if (!cin) {
                    cout << "\nInvalid numeric input.\n";
                    cin.clear();
                    cin.ignore(
                        numeric_limits<streamsize>::max(), '\n'
                    );
                    break;
                }

                travelNetwork.updateTraffic(
                    source, destination, multiplier
                );

                break;
            }

            case 6:

                cout << "\nEnter source city: ";
                cin >> source;

                cout << "Enter destination city: ";
                cin >> destination;

                travelNetwork.displayDirectConnection(
                    source, destination
                );

                break;

            case 7: {

                cout << "\nEnter source city: ";
                cin >> source;

                cout << "Enter destination city: ";
                cin >> destination;

                int modeChoice;

                cout << "\nSelect report type:\n";
                cout << "1. Shortest Route\n";
                cout << "2. Cheapest Route\n";
                cout << "3. Fastest Route\n";
                cout << "Choice: ";

                if (!(cin >> modeChoice) ||
                    modeChoice < 1 || modeChoice > 3) {

                    cout << "\nInvalid report type.\n";

                    cin.clear();
                    cin.ignore(
                        numeric_limits<streamsize>::max(), '\n'
                    );

                    break;
                }

                OptimizationMode mode;

                if (modeChoice == 1)
                    mode = OptimizationMode::SHORTEST;

                else if (modeChoice == 2)
                    mode = OptimizationMode::CHEAPEST;

                else
                    mode = OptimizationMode::FASTEST;

                RouteResult result =
                    travelNetwork.calculateOptimalRoute(
                        source, destination, mode
                    );

                if (result.found) {

                    ReportGenerator::generateRouteReport(
                        result, source, destination, mode
                    );

                    ReportGenerator::generateTraversalReport(
                        result, source, destination
                    );
                }
                else {
                    cout << "\nNo valid route found. "
                         << "Report was not generated.\n";
                }

                break;
            }

            case 8:

                cout << "\nThank you for using "
                     << "Dijkstra Travel Planner!\n";

                return 0;

            default:

                cout << "\nInvalid choice. Try again.\n";
        }
    }

    return 0;
}
