import unittest
from datetime import date
from types import SimpleNamespace

from app.multimodal_router import MultimodalRouter


class FakeMetro:
    def __init__(self):
        self.stops = {
            "A1": {"stop_id": "A1", "name": "Origin A", "latitude": 28.60, "longitude": 77.20, "location_type": "0"},
            "A2": {"stop_id": "A2", "name": "Origin B", "latitude": 28.601, "longitude": 77.201, "location_type": "0"},
            "B1": {"stop_id": "B1", "name": "Destination A", "latitude": 28.62, "longitude": 77.22, "location_type": "0"},
            "B2": {"stop_id": "B2", "name": "Destination B", "latitude": 28.621, "longitude": 77.221, "location_type": "0"},
        }
        self.routes = {
            "BLUE": {"long_name": "Blue Line", "color": "176B50"},
            "YELLOW": {"long_name": "Yellow Line", "color": "E8B923"},
        }
        self.adjacency = {
            "A1": [{"to": "B1", "route_id": "BLUE", "duration_s": 600, "distance_m": 5000, "transfer": False, "geometry": [[28.6,77.2],[28.62,77.22]], "service_id": "WK", "shape_id": "S1"}],
            "A2": [
                {"to": "B2", "route_id": "BLUE", "duration_s": 500, "distance_m": 4500, "transfer": False, "geometry": [[28.601,77.201],[28.621,77.221]], "service_id": "WK", "shape_id": "S1"},
            ],
            "B1": [],
            "B2": [],
        }

    def nearby_stations(self, lat, lon, limit=5):
        if lat < 28.61:
            items = [
                {**self.stops["A1"], "distance_m": 300},
                {**self.stops["A2"], "distance_m": 500},
            ]
        else:
            items = [
                {**self.stops["B1"], "distance_m": 250},
                {**self.stops["B2"], "distance_m": 400},
            ]
        return items[:limit]

    def _active_service_ids(self, service_date):
        return {"WK"}


class MultimodalRouterTests(unittest.TestCase):
    def setUp(self):
        self.router = MultimodalRouter(FakeMetro())
        self.origin = {"name": "Origin", "latitude": 28.60, "longitude": 77.20}
        self.destination = {"name": "Destination", "latitude": 28.62, "longitude": 77.22}

    def test_graph_contains_metro_nodes_and_edges(self):
        self.assertEqual(len(self.router.graph.nodes), 4)
        self.assertEqual(len(self.router.graph.adjacency["metro:A1"]), 1)

    def test_candidate_pairs_return_ranked_alternatives(self):
        result = self.router.plan(self.origin, self.destination, "fastest", 3)
        self.assertEqual(result["candidate_counts"]["evaluated_pairs"], 4)
        self.assertGreaterEqual(len(result["alternatives"]), 1)
        self.assertEqual(result["recommended_alternative_id"], "journey-1")
        self.assertEqual(result["alternatives"][0]["strategy"], "fastest")
        self.assertFalse(result["data_quality"]["schedule_used"])

    def test_cheapest_is_rejected_without_fare_data(self):
        with self.assertRaisesRegex(ValueError, "verified fare data"):
            self.router.plan(self.origin, self.destination, "cheapest")

    def test_alternatives_are_station_pair_distinct(self):
        result = self.router.plan(self.origin, self.destination, "fastest", 5)
        pairs = [tuple(item["candidate_pair"]) for item in result["alternatives"]]
        self.assertEqual(len(pairs), len(set(pairs)))


if __name__ == "__main__":
    unittest.main()
