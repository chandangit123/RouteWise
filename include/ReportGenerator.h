
#ifndef REPORT_GENERATOR_H
#define REPORT_GENERATOR_H

#include "Graph.h"
#include <string>

using namespace std;

class ReportGenerator {
public:

    static void generateRouteReport(
        const RouteResult& result,
        const string& source,
        const string& destination,
        OptimizationMode mode
    );

    static void generateTraversalReport(
        const RouteResult& result,
        const string& source,
        const string& destination
    );
};

#endif
