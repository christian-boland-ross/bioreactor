import unittest
from unittest.mock import patch

from data_analysis.analysis import stats_main


def rows(count):
    return [
        {"elapsed_ms": index, "temp": 25.0, "ph": 6.8, "rpm": 1000.0}
        for index in range(count)
    ]


class AnalysisRowsTests(unittest.TestCase):
    def test_build_rows_skips_incomplete_sensor_samples(self):
        readings = {
            "temp": [
                {"elapsed_ms": 1000, "value": None},
                {"elapsed_ms": 2000, "value": 25.0},
            ],
            "ph": [
                {"elapsed_ms": 1000, "value": 6.8},
                {"elapsed_ms": 2000, "value": 6.9},
            ],
            "rpm": [
                {"elapsed_ms": 1000, "value": 1000},
                {"elapsed_ms": 2000, "value": 1100},
            ],
        }

        self.assertEqual(
            stats_main.build_rows(readings),
            [{"elapsed_ms": 2000, "temp": 25.0, "ph": 6.9, "rpm": 1100.0}],
        )

    def test_baseline_uses_live_rows_when_they_meet_training_minimum(self):
        live_rows = rows(50)

        with (
            patch.object(stats_main, "get_memory_rows", return_value=live_rows),
            patch.object(stats_main, "get_history_rows") as get_history_rows,
            patch.object(stats_main.baseline, "update_baseline", return_value=(True, "updated", None)) as update,
        ):
            result = stats_main.update_baseline()

        get_history_rows.assert_not_called()
        update.assert_called_once_with(live_rows, False)
        self.assertEqual(result, (True, "updated", None))

    def test_baseline_uses_no_fault_fallback_when_live_session_is_insufficient(self):
        nofault_rows = rows(60)
        live_rows = rows(10)

        with (
            patch.object(stats_main, "get_memory_rows", return_value=live_rows),
            patch.object(stats_main, "get_history_rows") as get_history_rows,
            patch.object(stats_main, "get_nofault_rows", return_value=nofault_rows),
            patch.object(stats_main.baseline, "update_baseline", return_value=(True, "updated", None)) as update,
        ):
            stats_main.update_baseline()

        get_history_rows.assert_not_called()
        update.assert_called_once_with(nofault_rows, False)


if __name__ == "__main__":
    unittest.main()
