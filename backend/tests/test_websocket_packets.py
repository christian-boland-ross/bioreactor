import unittest
from datetime import datetime

from data_analysis.websocket.packets import create_dashboard_packet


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


if __name__ == "__main__":
    unittest.main()
