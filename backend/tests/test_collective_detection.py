import unittest

from data_analysis.analysis import collective_detection


class CollectiveDetectionTests(unittest.TestCase):
    def setUp(self):
        self.baseline = {
            "variables": {
                sensor: {"median": 0.0, "mad": 0.1}
                for sensor in ("temp", "ph", "rpm")
            }
        }

    def test_ph_limit_ignores_moderate_shift_while_temperature_still_flags_it(self):
        rows = [
            {"elapsed_ms": i * 1000, "temp": 0.25, "ph": 0.25, "rpm": 0.0}
            for i in range(50)
        ]

        anomalies = collective_detection.find_collective_anomalies(
            rows, self.baseline
        )

        self.assertTrue(any(item["sensor"] == "temp" for item in anomalies))
        self.assertFalse(any(item["sensor"] == "ph" for item in anomalies))

    def test_ph_limit_still_detects_a_larger_sustained_shift(self):
        rows = [
            {"elapsed_ms": i * 1000, "temp": 0.0, "ph": 0.35, "rpm": 0.0}
            for i in range(50)
        ]

        anomalies = collective_detection.find_collective_anomalies(
            rows, self.baseline
        )

        self.assertTrue(any(item["sensor"] == "ph" for item in anomalies))


if __name__ == "__main__":
    unittest.main()
