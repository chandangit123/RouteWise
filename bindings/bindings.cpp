
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "Graph.h"

namespace py = pybind11;

PYBIND11_MODULE(dijkstra_engine, m) {

    m.doc() = "C++ Dijkstra Travel Planner Engine";

    // Expose optimization modes
    py::enum_<OptimizationMode>(m, "OptimizationMode")
        .value("SHORTEST", OptimizationMode::SHORTEST)
        .value("CHEAPEST", OptimizationMode::CHEAPEST)
        .value("FASTEST", OptimizationMode::FASTEST);

    // Expose route result
    py::class_<RouteResult>(m, "RouteResult")
        .def_readonly("found", &RouteResult::found)
        .def_readonly("path", &RouteResult::path)
        .def_readonly("total_weight", &RouteResult::totalWeight)
        .def_readonly("total_distance", &RouteResult::totalDistance)
        .def_readonly("total_cost", &RouteResult::totalCost)
        .def_readonly("total_time", &RouteResult::totalTime)
        .def_readonly("traversal_order", &RouteResult::traversalOrder);

    // Expose Graph class
    py::class_<Graph>(m, "Graph")
        .def(py::init<>())

        .def("add_city", &Graph::addCity)

        .def(
            "add_route",
            &Graph::addRoute,
            py::arg("source"),
            py::arg("destination"),
            py::arg("distance"),
            py::arg("cost"),
            py::arg("speed"),
            py::arg("traffic"),
            py::arg("bidirectional") = true,
            py::arg("road_type") = "unknown"
        )

        .def(
            "calculate_optimal_route",
            &Graph::calculateOptimalRoute
        )

        // Update traffic on a specific route
        .def(
            "update_traffic",
            &Graph::updateTraffic
        )

        // Update traffic across all routes
        .def(
            "update_all_traffic",
            &Graph::updateAllTraffic
        )

        .def(
            "update_traffic_by_road_type",
            &Graph::updateTrafficByRoadType
        )

        .def(
            "has_direct_connection",
            &Graph::hasDirectConnection
        )

        .def(
            "filter_reachable_candidates",
            &Graph::filterReachableCandidates
        )

        .def("get_city_count", &Graph::getCityCount);
}
