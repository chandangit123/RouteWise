
from backend.app.location_router import RealRoadRouter

router = RealRoadRouter()

source = {
    "latitude": 28.6314291,
    "longitude": 77.2167421
}

destination = {
    "latitude": 28.3957726,
    "longitude": 77.3102776
}

print("\n========== FARIDABAD ROUTE TEST ==========")

for mode in ["shortest", "cheapest", "fastest"]:

    result = router.calculate_route(
        source,
        destination,
        mode
    )

    print(f"\nMode: {mode}")

    if result["found"]:
        print("Route found: YES")
        print(f"Distance: {result['total_distance_km']:.2f} km")
        print(f"Cost: Rs. {result['estimated_cost_inr']:.2f}")
        print(
            f"Time: {result['estimated_time_hours'] * 60:.2f} minutes"
        )
        print(f"Road nodes: {result['number_of_road_nodes']}")
        print(f"Destination node: {result['destination_node']['node_id']}")
        print(
            f"Snap distance: "
            f"{result['destination_node']['snap_distance_km']:.3f} km"
        )
        print(f"Snap strategy: {result['snap_strategy']}")

        geometry = router.get_route_geometry(
            result["path"],
            mode
        )

        print(f"Geometry points: {len(geometry['geometry'])}")

    else:
        print("Route found: NO")
        print(result)

print("\n========== TEST COMPLETE ==========")
