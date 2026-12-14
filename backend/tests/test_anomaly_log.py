import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from data_analysis.analysis import anomaly_log
from data_analysis.websocket import server


class AnomalyLogTests(unittest.TestCase):
    def test_does_not_create_log_when_no_anomalies_are_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "test_anomaly_log.json"
            with (
                patch.object(anomaly_log, "LOG_PATH", log_path),
                patch.object(anomaly_log, "_logged_anomalies", set()),
            ):
                anomaly_log.log_anomalies([], [])

            self.assertFalse(log_path.exists())

    def test_analysis_cycle_sends_detections_to_anomaly_log(self):
        rows = [{"elapsed_ms": 1000, "temp": 30.1, "ph": 7.0, "rpm": 500}]
        anomalies = [
            {
                "elapsed_ms": 1000,
                "sensor": "temp",
                "method": "modified z-score",
                "score": 4.2,
            }
        ]
        packet = {"type": "analysis"}

        with (
            patch.object(server.stats_main, "get_memory_rows", return_value=rows),
            patch.object(server.stats_main, "check_rows", return_value=anomalies),
            patch.object(server.anomaly_log, "log_anomalies") as log_anomalies,
            patch.object(server.packets, "analysis_packet", return_value=packet),
        ):
            result = server.make_analysis_packet()

        self.assertIs(result, packet)
        log_anomalies.assert_called_once_with(anomalies, rows)

    def test_persists_each_anomaly_once_per_run(self):
        anomaly = {
            "index": 0,
            "elapsed_ms": 1000,
            "sensor": "temp",
            "method": "modified z-score",
            "score": 4.2,
        }
        rows = [{"elapsed_ms": 1000, "temp": 31.0, "ph": 7.0, "rpm": 500}]

        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "test_anomaly_log.json"
            with (
                patch.object(anomaly_log, "LOG_PATH", log_path),
                patch.object(anomaly_log, "_logged_anomalies", set()),
            ):
                anomaly_log.log_anomalies([anomaly], rows)
                anomaly_log.log_anomalies([anomaly], rows)

            with log_path.open("r", encoding="utf-8") as file:
                saved = json.load(file)

        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["method"], "modified z-score")
        self.assertEqual(saved[0]["anomaly_type"], "point")
        self.assertEqual(saved[0]["sensor"], "temp")
        self.assertEqual(saved[0]["elapsed_ms"], 1000)
        self.assertEqual(
            saved[0]["reading_values"],
            [{"elapsed_ms": 1000, "temp": 31.0, "ph": 7.0, "rpm": 500}],
        )
        self.assertIn("run_id", saved[0])
        self.assertIn("detected_at", saved[0])

    def test_initializes_empty_log_file(self):
        anomaly = {
            "index": 0,
            "elapsed_ms": 1000,
            "sensor": "temp",
            "method": "modified z-score",
            "score": 4.2,
        }
        rows = [{"elapsed_ms": 1000, "temp": 31.0, "ph": 7.0, "rpm": 500}]

        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "test_anomaly_log.json"
            log_path.touch()
            with (
                patch.object(anomaly_log, "LOG_PATH", log_path),
                patch.object(anomaly_log, "_logged_anomalies", set()),
            ):
                anomaly_log.log_anomalies([anomaly], rows)

            with log_path.open("r", encoding="utf-8") as file:
                saved = json.load(file)

        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["anomaly_type"], "point")

    def test_persists_all_rows_in_collective_anomaly_range(self):
        anomaly = {
            "index": 1,
            "end_index": 2,
            "elapsed_ms": 2000,
            "end_elapsed_ms": 3000,
            "sensor": "ph",
            "method": "ewma shift up",
            "score": 4.2,
        }
        rows = [
            {"elapsed_ms": 1000, "temp": 30.0, "ph": 7.0, "rpm": 500},
            {"elapsed_ms": 2000, "temp": 30.1, "ph": 7.5, "rpm": 500},
            {"elapsed_ms": 3000, "temp": 30.2, "ph": 7.6, "rpm": 510},
        ]

        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "test_anomaly_log.json"
            with (
                patch.object(anomaly_log, "LOG_PATH", log_path),
                patch.object(anomaly_log, "_logged_anomalies", set()),
            ):
                anomaly_log.log_anomalies([anomaly], rows)

            with log_path.open("r", encoding="utf-8") as file:
                saved = json.load(file)

        self.assertEqual(saved[0]["anomaly_type"], "collective")
        self.assertEqual(
            saved[0]["reading_values"],
            [
                {"elapsed_ms": 2000, "temp": 30.1, "ph": 7.5, "rpm": 500},
                {"elapsed_ms": 3000, "temp": 30.2, "ph": 7.6, "rpm": 510},
            ],
        )

    def test_persists_contextual_type_and_reading_values(self):
        anomaly = {
            "index": 0,
            "elapsed_ms": 1000,
            "sensor": "ph",
            "method": "regression residual",
            "score": 4.0,
        }
        rows = [{"elapsed_ms": 1000, "temp": 30.0, "ph": 7.5, "rpm": 500}]

        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "test_anomaly_log.json"
            with (
                patch.object(anomaly_log, "LOG_PATH", log_path),
                patch.object(anomaly_log, "_logged_anomalies", set()),
            ):
                anomaly_log.log_anomalies([anomaly], rows)

            with log_path.open("r", encoding="utf-8") as file:
                saved = json.load(file)

        self.assertEqual(saved[0]["anomaly_type"], "contextual")
        self.assertEqual(saved[0]["reading_values"], rows)

    def test_extends_existing_collective_event_with_new_readings(self):
        first_anomaly = {
            "index": 0,
            "end_index": 1,
            "elapsed_ms": 1000,
            "end_elapsed_ms": 2000,
            "sensor": "ph",
            "method": "ewma shift up",
            "score": 4.0,
        }
        second_anomaly = {
            **first_anomaly,
            "end_index": 2,
            "end_elapsed_ms": 3000,
            "score": 4.5,
        }
        rows = [
            {"elapsed_ms": 1000, "temp": 30.0, "ph": 7.4, "rpm": 500},
            {"elapsed_ms": 2000, "temp": 30.1, "ph": 7.5, "rpm": 500},
            {"elapsed_ms": 3000, "temp": 30.2, "ph": 7.6, "rpm": 510},
        ]

        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "test_anomaly_log.json"
            with (
                patch.object(anomaly_log, "LOG_PATH", log_path),
                patch.object(anomaly_log, "_logged_anomalies", set()),
            ):
                anomaly_log.log_anomalies([first_anomaly], rows[:2])
                anomaly_log.log_anomalies([second_anomaly], rows)

            with log_path.open("r", encoding="utf-8") as file:
                saved = json.load(file)

        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["end_elapsed_ms"], 3000)
        self.assertEqual(saved[0]["score"], 4.5)
        self.assertEqual(
            saved[0]["reading_values"],
            rows,
        )


if __name__ == "__main__":
    unittest.main()
