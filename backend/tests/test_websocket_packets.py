import unittest
from datetime import datetime
from unittest.mock import patch

from data_analysis.websocket.packets import analysis_packet, create_dashboard_packet


class SensorPacketTests(unittest.TestCase):
    def test_mqtt_values_map_to_dashboard_contract(self):
        packet = create_dashboard_packet(25.4, 6.8, 1200)

        self.assertEqual(
            set(packet),
            {"timestamp", "temperature", "ph", "stirringSpeed"},
        )
        datetime.fromisoformat(packet["timestamp"])
        self.assertEqual(packet["temperature"], 25.4)
        self.assertEqual(packet["ph"], 6.8)
        self.assertEqual(packet["stirringSpeed"], 1200)

    def test_packet_preserves_unavailable_sensor_values(self):
        packet = create_dashboard_packet(None, 6.8, 1200)

        self.assertIsNone(packet["temperature"])
        self.assertEqual(packet["ph"], 6.8)

    def test_analysis_packet_reports_synchronized_reading_count(self):
        rows = [
            {"elapsed_ms": 1000, "temp": 25.4, "ph": 6.8, "rpm": 1200},
            {"elapsed_ms": 2000, "temp": 25.5, "ph": 6.9, "rpm": 1210},
        ]

        with patch("data_analysis.websocket.packets.baseline.get_baseline", return_value=None):
            packet = analysis_packet(rows, [])

        self.assertEqual(packet["type"], "analysis")
        self.assertEqual(packet["data"]["reading_count"], 2)


if __name__ == "__main__":
    unittest.main()
