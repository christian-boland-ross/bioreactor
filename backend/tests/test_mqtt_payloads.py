import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from data_analysis.mqtt import client, config


class MqttPayloadTests(unittest.TestCase):
    def test_start_handles_baseline_update_result(self):
        with (
            patch.object(config, "validate_mqtt_config"),
            patch(
                "data_analysis.analysis.stats_main.update_baseline",
                return_value=(False, "insufficient", None),
            ),
            patch.object(client.client, "connect_async") as connect_async,
            patch.object(client.client, "loop_start") as loop_start,
            patch("builtins.print"),
        ):
            client.start()

        connect_async.assert_called_once_with(config.MQTT_BROKER, config.MQTT_PORT, keepalive=60)
        loop_start.assert_called_once_with()

    def test_parses_reference_sensor_json(self):
        values, elapsed_ms = client.parse_sensor_payload(
            b'{"temp":25.40,"ph":6.80,"rpm":1200,"elapsed_ms":1000}'
        )

        self.assertEqual(values, {"temp": 25.4, "ph": 6.8, "rpm": 1200})
        self.assertIsInstance(values["rpm"], int)
        self.assertEqual(elapsed_ms, 1000)

    def test_parses_null_sensor_readings(self):
        values, elapsed_ms = client.parse_sensor_payload(
            b'{"temp":null,"ph":6.80,"rpm":1200,"elapsed_ms":1000}'
        )

        self.assertEqual(values, {"temp": None, "ph": 6.8, "rpm": 1200})
        self.assertEqual(elapsed_ms, 1000)
        self.assertEqual(client.validate_sensor_ranges(values), [])

    def test_rejects_malformed_or_impossible_sensor_json(self):
        payloads = (
            b'{"temp":25.40,"ph":6.80,"rpm":1200}',
            b'{"temp":25.40,"ph":6.80,"rpm":1200.0,"elapsed_ms":1000}',
            b'{"temp":25.40,"ph":null,"rpm":1200.0,"elapsed_ms":1000}',
            b'{"temp":null,"ph":6.80,"rpm":null,"elapsed_ms":1000}',
            b'{"temp":"nan","ph":6.80,"rpm":1200,"elapsed_ms":1000}',
            b'{"temp":25.40,"ph":6.80,"rpm":1200,"elapsed_ms":-1}',
            b'{"temp":25.40,"ph":6.80,"rpm":1200,"elapsed_ms":4294967296}',
            b'{"temp":25.40,"ph":6.80,"rpm":1200,"elapsed_ms":1000,"extra":true}',
        )

        for payload in payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    client.parse_sensor_payload(payload)

    def test_out_of_range_values_are_reported_but_kept(self):
        values, _ = client.parse_sensor_payload(
            b'{"temp":31,"ph":8,"rpm":1600,"elapsed_ms":1000}'
        )

        warnings = client.validate_sensor_ranges(values)
        self.assertEqual(len(warnings), 2)
        self.assertTrue(any(warning.startswith("ph=") for warning in warnings))
        self.assertTrue(any(warning.startswith("rpm=") for warning in warnings))
        self.assertEqual(values, {"temp": 31.0, "ph": 8.0, "rpm": 1600})

    def test_sensor_message_stores_all_values_with_elapsed_time(self):
        message = SimpleNamespace(
            topic=config.MQTT_SENSOR_TOPIC,
            payload=b'{"temp":25.40,"ph":6.80,"rpm":1200,"elapsed_ms":1000}',
            retain=False,
        )
        expected_records = [
            ("temp", {"elapsed_ms": 1000, "value": 25.4}),
            ("ph", {"elapsed_ms": 1000, "value": 6.8}),
            ("rpm", {"elapsed_ms": 1000, "value": 1200}),
        ]

        with (
            patch.dict(client.sensor_data, {sensor: [] for sensor in client.SENSOR_TYPES}, clear=True),
            patch.object(client.data_logger, "log_reading") as log_reading,
            patch("builtins.print"),
        ):
            client.on_message(None, None, message)

            self.assertEqual(log_reading.call_args_list, [call(*record) for record in expected_records])
            self.assertEqual(client.get_readings("rpm"), [{"elapsed_ms": 1000, "value": 1200}])

    def test_sensor_message_forwards_packet_and_only_logs_available_readings(self):
        message = SimpleNamespace(
            topic=config.MQTT_SENSOR_TOPIC,
            payload=b'{"temp":null,"ph":6.80,"rpm":1200,"elapsed_ms":1000}',
            retain=False,
        )
        expected_records = [
            ("ph", {"elapsed_ms": 1000, "value": 6.8}),
            ("rpm", {"elapsed_ms": 1000, "value": 1200}),
        ]
        on_sensor_reading = Mock()

        with (
            patch.dict(client.sensor_data, {sensor: [] for sensor in client.SENSOR_TYPES}, clear=True),
            patch.object(client.data_logger, "log_reading") as log_reading,
            patch("builtins.print"),
        ):
            client.on_message(None, on_sensor_reading, message)

            self.assertEqual(log_reading.call_args_list, [call(*record) for record in expected_records])
            on_sensor_reading.assert_called_once_with(
                {"temp": None, "ph": 6.8, "rpm": 1200},
                1000,
            )

    def test_status_message_is_processed_and_retention_is_preserved_in_feedback(self):
        message = SimpleNamespace(
            topic=config.MQTT_STATUS_TOPIC,
            payload=b"offline",
            retain=True,
        )

        with patch.object(client, "gateway_status", None), patch("builtins.print") as print_message:
            client.on_message(None, None, message)

            self.assertEqual(client.gateway_status, "offline")
            print_message.assert_called_once_with("Gateway status: offline (retained)")

    def test_broker_disconnect_marks_gateway_status_unknown(self):
        callback = Mock()
        with patch.object(client, "gateway_status", "online"), patch("builtins.print"):
            client.on_disconnect(
                None,
                client.MqttCallbacks(gateway_status=callback),
                None,
                "connection lost",
                None,
            )

        self.assertIsNone(client.gateway_status)
        callback.assert_called_once_with("unknown")

    def test_broker_disconnect_flushes_and_prints_saved_sensor_counts(self):
        saved_data = {
            "temp": [{"value": 25.4}],
            "ph": [{"value": 6.8}, {"value": 6.9}],
            "rpm": [{"value": 1200}, {"value": 1210}, {"value": 1220}],
        }

        with (
            patch.object(client.data_logger, "flush") as flush,
            patch.object(client.data_logger, "load_log_file", return_value=saved_data),
            patch("builtins.print") as print_message,
        ):
            client.on_disconnect(None, None, None, "connection lost", None)

        flush.assert_called_once_with()
        self.assertIn(
            call(f"Readings stored in {config.LOG_FILE_PATH}:"),
            print_message.call_args_list,
        )
        self.assertIn(call("  temp: 1"), print_message.call_args_list)
        self.assertIn(call("  ph: 2"), print_message.call_args_list)
        self.assertIn(call("  rpm: 3"), print_message.call_args_list)

    def test_parses_only_documented_gateway_statuses(self):
        self.assertEqual(client.parse_status_payload(b"online"), "online")
        self.assertEqual(client.parse_status_payload(b"offline"), "offline")

        with self.assertRaises(ValueError):
            client.parse_status_payload(b"connected")

    def test_subscribes_to_reference_topics_at_expected_qos(self):
        self.assertEqual(
            client.MQTT_SUBSCRIPTIONS,
            [(config.MQTT_SENSOR_TOPIC, 0)],
        )


if __name__ == "__main__":
    unittest.main()
