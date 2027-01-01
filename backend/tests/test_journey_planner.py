import unittest

from app.journey_planner import JourneyPlanner


class FakeRoad:
    def compare_routes(self, origin, destination):
        return {
            "fastest": {"found": True, "path": ["a", "b"], "total_distance_km": 5,
                        "estimated_cost_inr": 50, "estimated_time_hours": .2,
                        "source_node": {"snap_distance_km": .1},
                        "destination_node": {"snap_distance_km": .2}},
            "shortest": {"found": True, "path": ["a", "c", "b"], "total_distance_km": 4,
                         "estimated_cost_inr": 55, "estimated_time_hours": .25,
                         "source_node": {"snap_distance_km": .1},
                         "destination_node": {"snap_distance_km": .2}},
            "cheapest": {"found": True, "path": ["a", "d", "b"], "total_distance_km": 6,
                         "estimated_cost_inr": 35, "estimated_time_hours": .3,
                         "source_node": {"snap_distance_km": .1},
                         "destination_node": {"snap_distance_km": .2}},
        }

    def get_route_geometry(self, path, mode):
        return {"geometry": [[28.6, 77.2], [28.7, 77.3]],
                "traffic_type": "simulated", "traffic_scenario": "normal"}


class FakeMetro:
    def plan(self, origin, destination, strategy, alternatives):
        return {
            "alternatives": [{
                "alternative_id": "journey-1",
                "origin_station": {"name": "Station A", "latitude": 28.61, "longitude": 77.21},
                "destination_station": {"name": "Station B", "latitude": 28.69, "longitude": 77.29},
                "access_walk_m": 300, "egress_walk_m": 200,
                "estimated_access_seconds": 240, "estimated_egress_seconds": 160,
                "estimated_total_duration_seconds": 1200,
                "total_metro_distance_m": 6000, "walking_distance_m": 500,
                "total_transfer_walk_m": 0, "transfer_count": 0,
                "candidate_pair": ["A", "B"], "data_quality": {"schedule_used": False},
                "optimization": {"objective": strategy},
                "legs": [{
                    "from": {"name": "Station A", "latitude": 28.61, "longitude": 77.21},
                    "to": {"name": "Station B", "latitude": 28.69, "longitude": 77.29},
                    "geometry": [[28.61, 77.21], [28.69, 77.29]],
                    "distance_m": 6000, "duration_seconds": 800,
                    "transfer": False, "line": "Blue Line", "line_id": "BLUE", "line_color": "176B50"
                }]
            }]
        }


class JourneyPlannerTests(unittest.TestCase):
    def setUp(self):
        self.planner = JourneyPlanner(FakeRoad(), FakeMetro())
        self.origin = {"name": "Origin", "latitude": 28.6, "longitude": 77.2}
        self.destination = {"name": "Destination", "latitude": 28.7, "longitude": 77.3}

    def test_returns_road_and_metro_complete_journeys(self):
        result = self.planner.plan(self.origin, self.destination, "fastest", ["car", "metro"], 8)
        self.assertEqual({item["mode"] for item in result["alternatives"]}, {"road", "metro"})
        self.assertEqual(result["recommended_alternative_id"], "road-fastest")
        self.assertIn("legs", result["alternatives"][0])

    def test_respects_permitted_modes(self):
        result = self.planner.plan(self.origin, self.destination, "fastest", ["car"], 5)
        self.assertTrue(all(item["mode"] == "road" for item in result["alternatives"]))

    def test_cheapest_excludes_unpriced_metro(self):
        result = self.planner.plan(self.origin, self.destination, "cheapest", ["car", "metro"], 5)
        self.assertTrue(all(item["fare"]["amount"] is not None for item in result["alternatives"]))
        self.assertEqual(result["recommended_alternative_id"], "road-cheapest")

    def test_walking_only_rejected_without_pedestrian_graph(self):
        with self.assertRaisesRegex(ValueError, "pedestrian network"):
            self.planner.plan(self.origin, self.destination, "fastest", ["walk"])

    def test_unknown_mode_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported transport modes"):
            self.planner.plan(self.origin, self.destination, "fastest", ["ferry"])


if __name__ == "__main__":
    unittest.main()
