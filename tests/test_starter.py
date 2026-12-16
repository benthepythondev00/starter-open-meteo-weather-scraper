import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_open_meteo  # noqa: E402

SAMPLE_ROW = {
    "location": "Berlin",
    "country": "Germany",
    "region": "State of Berlin",
    "latitude": 52.528915,
    "longitude": 13.423877,
    "elevation": 46,
    "timezone": "Europe/Berlin",
    "temperature_unit": "°C",
    "current": {
        "time": "2026-11-30T13:00",
        "temperature": 1.1,
        "apparent_temperature": -2.5,
        "humidity": 76,
        "precipitation": 0,
        "weather_code": 1,
        "weather": "Mainly clear",
        "wind_speed": 7.2,
        "wind_direction": 174,
        "is_day": True,
    },
    "daily": [
        {
            "date": "2026-11-30",
            "weather_code": 3,
            "weather": "Overcast",
            "temp_max": 1.8,
            "temp_min": -1.5,
            "apparent_max": -1.5,
            "precipitation_sum": 0,
            "precipitation_probability_max": 0,
            "wind_speed_max": 12.7,
            "uv_index_max": 1.15,
            "sunrise": "2026-11-30T07:52",
            "sunset": "2026-11-30T15:56",
        },
        {
            "date": "2026-12-01",
            "weather_code": 3,
            "weather": "Overcast",
            "temp_max": 4.7,
            "temp_min": 0.5,
            "apparent_max": 0.7,
            "precipitation_sum": 0,
            "precipitation_probability_max": 0,
            "wind_speed_max": 11,
            "uv_index_max": 1.1,
            "sunrise": "2026-12-01T07:54",
            "sunset": "2026-12-01T15:56",
        },
        {
            "date": "2026-12-02",
            "weather_code": 61,
            "weather": "Slight rain",
            "temp_max": 4,
            "temp_min": -0.1,
            "apparent_max": 1.2,
            "precipitation_sum": 0.6,
            "precipitation_probability_max": 35,
            "wind_speed_max": 10.9,
            "uv_index_max": 1.15,
            "sunrise": "2026-12-02T07:55",
            "sunset": "2026-12-02T15:55",
        },
    ],
    "query": "Berlin",
}


class OpenMeteoStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamps(self) -> None:
        payload = fetch_open_meteo.build_input()
        self.assertEqual(payload["locations"], ["Berlin", "London"])
        self.assertEqual(payload["forecastDays"], 7)
        self.assertEqual(payload["temperatureUnit"], "celsius")
        self.assertEqual(payload["windSpeedUnit"], "kmh")

        payload = fetch_open_meteo.build_input(
            locations=[" Berlin ", "52.52,13.41", "Berlin"],
            forecast_days=99,
            temperature_unit="fahrenheit",
            wind_speed_unit="mph",
        )
        self.assertEqual(payload["locations"], ["Berlin", "52.52,13.41"])
        self.assertEqual(payload["forecastDays"], 16)
        self.assertEqual(payload["temperatureUnit"], "fahrenheit")
        self.assertEqual(payload["windSpeedUnit"], "mph")

        payload = fetch_open_meteo.build_input(locations=[], forecast_days=0)
        self.assertEqual(payload["locations"], ["Berlin", "London"])
        self.assertEqual(payload["forecastDays"], 1)

    def test_build_input_validates_units_and_location_length(self) -> None:
        with self.assertRaises(ValueError):
            fetch_open_meteo.build_input(temperature_unit="kelvin")
        with self.assertRaises(ValueError):
            fetch_open_meteo.build_input(wind_speed_unit="knots")
        with self.assertRaises(ValueError):
            fetch_open_meteo.build_input(locations=["x" * 201])
        with self.assertRaises(ValueError):
            fetch_open_meteo.build_input(locations=[f"city-{i}" for i in range(201)])

    def test_estimate_cap_and_run_url(self) -> None:
        payload = fetch_open_meteo.build_input(locations=["Berlin", "London"])
        self.assertAlmostEqual(fetch_open_meteo.estimate_cap(payload), 0.00305, places=6)
        one = fetch_open_meteo.build_input(locations=["Berlin"])
        self.assertAlmostEqual(fetch_open_meteo.estimate_cap(one, memory_mb=2048), 0.0016, places=6)
        url = fetch_open_meteo.build_run_url(max_charge_usd=0.00305, memory_mb=512)
        self.assertIn("/acts/benthepythondev~open-meteo-weather-scraper/run-sync-get-dataset-items?", url)
        self.assertIn("maxTotalChargeUsd=0.00305", url)
        self.assertIn("memory=512", url)

    def test_normalize_adds_derived_fields(self) -> None:
        normal = fetch_open_meteo.normalize_row(SAMPLE_ROW)
        self.assertEqual(normal["days_returned"], 3)
        self.assertEqual(normal["forecast_max"], 4.7)
        self.assertEqual(normal["forecast_min"], -1.5)
        self.assertEqual(normal["wet_days"], 1)
        self.assertEqual(normal["uv_index_peak"], 1.15)
        self.assertEqual(normal["daily"][0]["temp_range"], 3.3)
        self.assertEqual(normal["daily"][2]["temp_range"], 4.1)
        self.assertEqual(normal["location"], "Berlin")
        self.assertEqual(normal["current"]["temperature"], 1.1)

    def test_derived_fields_handle_missing_values(self) -> None:
        missing = fetch_open_meteo.normalize_row({"status": "no_results", "message": "no rows"})
        self.assertEqual(missing["days_returned"], 0)
        self.assertIsNone(missing["forecast_max"])
        self.assertIsNone(missing["forecast_min"])
        self.assertEqual(missing["wet_days"], 0)
        self.assertIsNone(missing["uv_index_peak"])

        partial = fetch_open_meteo.normalize_row({"daily": [{"temp_max": None, "temp_min": 2, "precipitation_sum": None}]})
        self.assertEqual(partial["days_returned"], 1)
        self.assertIsNone(partial["forecast_max"])
        self.assertEqual(partial["forecast_min"], 2)
        self.assertIsNone(partial["daily"][0]["temp_range"])

    def test_csv_output_keeps_all_columns(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "weather.csv"
            fetch_open_meteo.write_csv([SAMPLE_ROW], str(path))
            with path.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["query"], "Berlin")
        self.assertEqual(rows[0]["temperature"], "1.1")
        self.assertEqual(rows[0]["weather"], "Mainly clear")
        self.assertEqual(rows[0]["days_returned"], "3")
        self.assertEqual(rows[0]["forecast_max"], "4.7")
        self.assertEqual(rows[0]["wet_days"], "1")
        self.assertIsNone(rows[0]["status"] or None)

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [sys.executable, "python/fetch_open_meteo.py", "--location", "Berlin", "--forecast-days", "3", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"]["locations"], ["Berlin"])
        self.assertEqual(payload["input"]["forecastDays"], 3)
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00155, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            ["node", "node/fetch_open_meteo.mjs", "--location", "Berlin", "--forecast-days", "3", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"]["locations"], ["Berlin"])
        self.assertEqual(payload["input"]["forecastDays"], 3)
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00155, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        py = subprocess.run(
            [sys.executable, "python/fetch_open_meteo.py", "--location", "Berlin,London", "--temperature-unit", "fahrenheit", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        node = subprocess.run(
            ["node", "node/fetch_open_meteo.mjs", "--location", "Berlin,London", "--temperature-unit", "fahrenheit", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))


if __name__ == "__main__":
    unittest.main()
