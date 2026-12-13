import json
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from pprint import pformat
from unittest.mock import patch

from data_analysis.analysis import baseline, stats_main


class StatsMainTests(unittest.TestCase):
    def test_get_nofault_rows_reads_and_joins_baseline_log(self):
        baseline_log = {
            "temp": [
                {"elapsed_ms": 1000, "value": 30.1},
                {"elapsed_ms": 2000, "value": 30.2},
            ],
            "ph": [
                {"elapsed_ms": 1000, "value": 7.02},
                {"elapsed_ms": 2500, "value": 7.03},
            ],
            "rpm": [
                {"elapsed_ms": 1000, "value": 500},
                {"elapsed_ms": 2000, "value": 510},
            ],
        }

        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "baseline_log.json"
            log_path.write_text(json.dumps(baseline_log), encoding="utf-8")

            with patch.object(stats_main, "BASELINE_LOG_PATH", log_path):
                rows = stats_main.get_nofault_rows()

        self.assertEqual(
            rows,
            [{"elapsed_ms": 1000, "temp": 30.1, "ph": 7.02, "rpm": 500.0}],
        )

    def test_prints_baseline_when_update_succeeds(self):
        current_baseline = {"variables": {"temp": {"mean": 30.1}}}
        output = StringIO()

        with (
            patch.object(stats_main, "get_history_rows", return_value=[]),
            patch.object(
                baseline,
                "update_baseline",
                return_value=(True, baseline.REASON_UPDATED, None),
            ),
            patch.object(baseline, "get_baseline", return_value=current_baseline),
            patch("sys.stdout", output),
        ):
            result = stats_main.update_baseline()

        self.assertEqual(result, (True, baseline.REASON_UPDATED, None))
        self.assertIn("Baseline updated:", output.getvalue())
        self.assertIn(pformat(current_baseline), output.getvalue())

    def test_does_not_print_baseline_when_update_fails(self):
        output = StringIO()

        with (
            patch.object(stats_main, "get_history_rows", return_value=[]),
            patch.object(
                baseline,
                "update_baseline",
                return_value=(False, baseline.REASON_INSUFFICIENT, None),
            ),
            patch("sys.stdout", output),
        ):
            result = stats_main.update_baseline()

        self.assertEqual(result, (False, baseline.REASON_INSUFFICIENT, None))
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
