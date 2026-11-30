import unittest
from datetime import datetime

from bioreactor.websocket.packets import create_sensor_packet


class SensorPacketTests(unittest.TestCase):
    def test_packet_matches_dashboard_contract(self):
        packet = create_sensor_packet(0)

        self.assertEqual(
            set(packet),
            {"timestamp", "temperature", "ph", "stirringSpeed"},
        )
        datetime.fromisoformat(packet["timestamp"])

        for field in ("temperature", "ph", "stirringSpeed"):
            self.assertIsInstance(packet[field], (int, float))


if __name__ == "__main__":
    unittest.main()
