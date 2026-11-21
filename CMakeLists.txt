
cmake_minimum_required(VERSION 3.16)

project(DijkstraTravelPlanner)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Core graph library
add_library(TravelPlannerCore
    src/Graph.cpp
)

target_include_directories(TravelPlannerCore
    PUBLIC include
)

# Main application
add_executable(TravelPlanner
    src/main.cpp
    src/ReportGenerator.cpp
)

target_link_libraries(TravelPlanner
    PRIVATE TravelPlannerCore
)

# Automated testing
enable_testing()

add_executable(GraphTests
    tests/test_graph.cpp
)

target_link_libraries(GraphTests
    PRIVATE TravelPlannerCore
)

add_test(
    NAME GraphTests
    COMMAND $<TARGET_FILE:GraphTests>
)

# Performance Benchmark
add_executable(GraphBenchmark
    tests/benchmark.cpp
)

target_link_libraries(GraphBenchmark
    PRIVATE TravelPlannerCore
)

# Python and pybind11 integration
# Python and pybind11 integration
find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)

find_package(pybind11 CONFIG REQUIRED)

# Build C++ Python extension
pybind11_add_module(dijkstra_engine
    bindings/bindings.cpp
    src/Graph.cpp
)

target_include_directories(dijkstra_engine PRIVATE include)