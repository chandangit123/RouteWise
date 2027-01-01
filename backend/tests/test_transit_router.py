import csv
import tempfile
import unittest
import zipfile
from io import StringIO
from pathlib import Path

from app.transit_router import MetroNetwork


class MetroNetworkTests(unittest.TestCase):
    def make_feed(self, path):
        files = {
            "stops.txt": [["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"], ["A", "Station A", "28.6000", "77.2000", "0", ""], ["B", "Station B", "28.6100", "77.2100", "0", ""], ["C", "Station C", "28.6200", "77.2200", "0", ""]],
            "routes.txt": [["route_id", "route_short_name", "route_long_name", "route_type"], ["R1", "Blue", "Blue Line", "1"]],
            "trips.txt": [["route_id", "service_id", "trip_id", "shape_id"], ["R1", "WK", "T1", "S1"], ["R1", "SPECIAL", "T2", "S1"]],
            "stop_times.txt": [["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"], ["T1", "08:00:00", "08:00:00", "A", "1"], ["T1", "08:04:00", "08:04:00", "B", "2"], ["T1", "08:08:00", "08:08:00", "C", "3"], ["T2", "08:00:00", "08:00:00", "A", "1"], ["T2", "08:04:00", "08:04:00", "B", "2"], ["T2", "08:08:00", "08:08:00", "C", "3"]],
            "shapes.txt": [["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"], ["S1", "28.6000", "77.2000", "1"], ["S1", "28.6100", "77.2100", "2"], ["S1", "28.6200", "77.2200", "3"]],
            "calendar_dates.txt": [["service_id", "date", "exception_type"], ["WK", "20270102", "2"], ["SPECIAL", "20270102", "1"]],
            "calendar.txt": [["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"], ["WK", "1", "1", "1", "1", "1", "1", "1", "20200101", "20991231"]],
        }
        with zipfile.ZipFile(path, "w") as archive:
            for filename, rows in files.items():
                output = StringIO()
                csv.writer(output).writerows(rows)
                archive.writestr(filename, output.getvalue())

    def test_loads_stations_and_plans_connected_journey(self):
        with tempfile.TemporaryDirectory() as folder:
            feed = Path(folder) / "metro.zip"
            self.make_feed(feed)
            network = MetroNetwork(feed)
            self.assertEqual(network.status()["stations"], 3)
            self.assertEqual(network.status()["shapes"], 1)
            self.assertTrue(network.status()["service_calendar"]["covers_today"])
            from datetime import date
            self.assertNotIn("WK", network._active_service_ids(date(2027, 1, 2)))
            self.assertIn("SPECIAL", network._active_service_ids(date(2027, 1, 2)))
            result = network.plan({"latitude": 28.6001, "longitude": 77.2001}, {"latitude": 28.6199, "longitude": 77.2199})
            self.assertEqual(result["status"], "indicative")
            self.assertEqual(len(result["legs"]), 2)
            self.assertFalse(result["data_quality"]["schedule_used"])
            self.assertTrue(all(leg["geometry"] for leg in result["legs"]))

    def test_rejects_missing_feed(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                MetroNetwork(Path(folder) / "missing.zip")


if __name__ == "__main__":
    unittest.main()
