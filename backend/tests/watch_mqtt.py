"""Print raw and formatted JSON sensor messages from the configured broker.

Run from the backend directory with: python tests/watch_mqtt.py
"""

import json
import sys
from pathlib import Path

import paho.mqtt.client as mqtt

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_analysis.mqtt import config


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print(f"Connection failed: {reason_code}")
        return

    result, _ = client.subscribe(config.MQTT_SENSOR_TOPIC)
    if result != mqtt.MQTT_ERR_SUCCESS:
        print(f"Subscription failed for {config.MQTT_SENSOR_TOPIC}: {result}")
        return

    print(f"Connected to {config.MQTT_BROKER}:{config.MQTT_PORT}")
    print(f"Subscribed to {config.MQTT_SENSOR_TOPIC}")


def on_message(client, userdata, message):
    raw_payload = message.payload.decode("utf-8", errors="replace")
    print(f"\n[{message.topic}] Raw message:\n{raw_payload}")

    try:
        packet = json.loads(raw_payload)
    except json.JSONDecodeError as error:
        print(f"Could not format message as JSON: {error}")
        return

    print("Formatted JSON:")
    print(json.dumps(packet, indent=2, ensure_ascii=False))


def main():
    config.validate_mqtt_config()

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    )
    if config.MQTT_USERNAME:
        client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)

    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(config.MQTT_BROKER, config.MQTT_PORT, keepalive=60)
        print("Waiting for sensor readings. Press Ctrl+C to stop.")
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nStopping MQTT monitor.")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
