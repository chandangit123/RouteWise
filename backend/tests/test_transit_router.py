import csv
import tempfile
import unittest
import zipfile
from pathlib import Path

from app.transit_router import MetroNetwork


class MetroNetworkTests(unittest.TestCase):
    def make_feed(self, path: Path):
        files = {
            "stops.txt": [
                ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"],
                ["A", "Station A", "28.6000", "77.2000", "0", ""],
                ["B", "Station B", "28.6100", "77.2100", "0", ""],
                ["C", "Station C", "28.6200", "77.2200", "0", ""],
            ],
            "routes.txt": [
                ["route_id", "route_short_name", "route_long_name", "route_type"],
                ["R1", "Blue", "Blue Line", "1"],
            ],
            "trips.txt": [
                ["route_id", "service_id", "trip_id"],
                ["R1", "WK", "T1"],
            ],
            "stop_times.txt": [
                ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"],
                ["T1", "08:00:00", "08:00:00", "A", "1"],
                ["T1", "08:04:00", "08:04:00", "B", "2"],
                ["T1", "08:08:00", "08:08:00", "C", "3"],
            ],
        }
        with zipfile.ZipFile(path, "w") as archive:
            for filename, rows in files.items():
                from io import StringIO
                output = StringIO()
                csv.writer(output).writerows(rows)
                archive.writestr(filename, output.getvalue())

    def test_loads_stations_and_plans_connected_journey(self):
        with tempfile.TemporaryDirectory() as folder:
            feed = Path(folder) / "metro.zip"
            self.make_feed(feed)
            network = MetroNetwork(feed)
            status = network.status()
            self.assertEqual(status["stations"], 3)
            self.assertEqual(status["routes"], 1)
            result = network.plan(
                {"latitude": 28.6001, "longitude": 77.2001},
                {"latitude": 28.6199, "longitude": 77.2199},
            )
            self.assertEqual(result["status"], "indicative")
            self.assertEqual(len(result["legs"]), 2)
            self.assertFalse(result["data_quality"]["schedule_used"])

    def test_rejects_missing_feed(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                MetroNetwork(Path(folder) / "missing.zip")


if __name__ == "__main__":
    unittest.main()
