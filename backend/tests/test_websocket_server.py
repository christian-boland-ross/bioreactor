import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

from data_analysis.mqtt import client as mqtt_client, config
from data_analysis.websocket import server as websocket_server


class WebSocketBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_mqtt_sensor_message_reaches_dashboard_client(self):
        message = SimpleNamespace(
            topic=config.MQTT_SENSOR_TOPIC,
            payload=b'{"temp":null,"ph":6.80,"rpm":1200,"elapsed_ms":1000}',
            retain=False,
        )

        with (
            patch.dict(
                mqtt_client.sensor_data,
                {sensor: [] for sensor in mqtt_client.SENSOR_TYPES},
                clear=True,
            ),
            patch.object(mqtt_client.data_logger, "log_reading"),
            patch.object(websocket_server, "current_gateway_status", "unknown"),
            patch("builtins.print"),
        ):
            async with serve(
                websocket_server.handle_connection,
                "127.0.0.1",
                0,
            ) as server:
                port = server.sockets[0].getsockname()[1]
                async with connect(f"ws://127.0.0.1:{port}/ws") as dashboard:
                    initial_status = json.loads(await asyncio.wait_for(dashboard.recv(), 1))
                    self.assertEqual(
                        initial_status,
                        {"type": "gateway_status", "status": "unknown"},
                    )
                    baseline = json.loads(await asyncio.wait_for(dashboard.recv(), 1))
                    self.assertEqual(baseline["type"], "baseline")
                    callback = websocket_server.create_sensor_callback(
                        asyncio.get_running_loop()
                    )
                    await asyncio.to_thread(
                        mqtt_client.on_message,
                        None,
                        callback,
                        message,
                    )

                    packet = json.loads(await asyncio.wait_for(dashboard.recv(), 1))

        self.assertEqual(
            set(packet),
            {"timestamp", "temperature", "ph", "stirringSpeed"},
        )
        self.assertIsNone(packet["temperature"])
        self.assertEqual(packet["ph"], 6.8)
        self.assertEqual(packet["stirringSpeed"], 1200)

    async def test_mqtt_gateway_status_reaches_dashboard_client(self):
        message = SimpleNamespace(
            topic=config.MQTT_STATUS_TOPIC,
            payload=b"offline",
            retain=True,
        )

        with (
            patch.object(websocket_server, "current_gateway_status", "online"),
            patch("builtins.print"),
        ):
            async with serve(
                websocket_server.handle_connection,
                "127.0.0.1",
                0,
            ) as server:
                port = server.sockets[0].getsockname()[1]
                async with connect(f"ws://127.0.0.1:{port}/ws") as dashboard:
                    initial_status = json.loads(await asyncio.wait_for(dashboard.recv(), 1))
                    self.assertEqual(initial_status["status"], "online")
                    baseline = json.loads(await asyncio.wait_for(dashboard.recv(), 1))
                    self.assertEqual(baseline["type"], "baseline")

                    callbacks = mqtt_client.MqttCallbacks(
                        gateway_status=websocket_server.create_gateway_status_callback(
                            asyncio.get_running_loop()
                        )
                    )
                    await asyncio.to_thread(
                        mqtt_client.on_message,
                        None,
                        callbacks,
                        message,
                    )
                    status = json.loads(await asyncio.wait_for(dashboard.recv(), 1))

        self.assertEqual(
            status,
            {"type": "gateway_status", "status": "offline"},
        )


if __name__ == "__main__":
    unittest.main()
