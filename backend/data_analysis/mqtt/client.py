# Receives bioreactor sensor readings from the Mosquitto broker over MQTT.
#
# Live and mock readings use the reference JSON payload. Each sensor value is
# stored separately with the gateway elapsed time for statistics and analysis.
#
# Run this module directly to watch incoming data:
#     python -m data_analysis.mqtt.client

import json
import math
import signal
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import paho.mqtt.client as mqtt

from data_analysis.mqtt import config, data_logger, sim_data_converter


SensorValues = dict[str, float | int | None]
SensorCallback = Callable[[SensorValues, int], None]
GatewayStatus = Literal["online", "offline", "unknown"]
GatewayStatusCallback = Callable[[GatewayStatus], None]


@dataclass(frozen=True)
class MqttCallbacks:
    sensor_reading: SensorCallback | None = None
    gateway_status: GatewayStatusCallback | None = None


def _get_callbacks(userdata) -> MqttCallbacks:
    if isinstance(userdata, MqttCallbacks):
        return userdata
    if callable(userdata):
        return MqttCallbacks(sensor_reading=userdata)
    return MqttCallbacks()


# ---------- In-memory storage ----------
# Sensor fields included in live and mock JSON payloads.
SENSOR_TYPES = ["temp", "ph", "rpm"]
SENSOR_RANGES = {
    "temp": (20.0, 40.0),
    "ph": (3.0, 7.5),
    "rpm": (500, 1500),
}
MAX_ELAPSED_MS = (1 << 32) - 1
STATUS_VALUES = {"online", "offline"}
MQTT_SUBSCRIPTIONS = [
    (config.MQTT_SENSOR_TOPIC, 0),
    (config.MQTT_STATUS_TOPIC, 1),
    (config.MQTT_MOCK_TOPIC, 1),
]
gateway_status: str | None = None

# One list of readings per sensor, e.g. sensor_data["ph"] is a list of
# {"elapsed_ms": ..., "value": ...} dictionaries, oldest first.
sensor_data = {}
for sensor_name in SENSOR_TYPES:
    sensor_data[sensor_name] = []


def store_reading(sensor_type, record):
    """Adds a reading to its list, removing the oldest if the list is full."""

    readings = sensor_data[sensor_type]
    readings.append(record)

    if len(readings) > config.MAX_RECORDS_PER_SENSOR:
        readings.pop(0)  # index 0 is the oldest reading


def get_readings(sensor_type):
    """Returns a copy of the stored readings for one sensor (oldest first).

    This is how other files (e.g. statistics.py) should read the data.
    A copy is returned because the MQTT thread keeps changing the original
    list, and a copy will not change while the caller is working with it.
    """

    if sensor_type not in sensor_data:
        return []

    return list(sensor_data[sensor_type])


# ---------- Reading incoming messages ----------
def parse_sensor_payload(payload_bytes: bytes) -> tuple[dict[str, float | int], int]:
    """Parse the reference JSON payload."""

    try:
        text = payload_bytes.decode("utf-8").strip()
    except UnicodeDecodeError as error:
        raise ValueError("payload is not valid UTF-8") from error

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError("payload must be valid JSON") from error

    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")

    expected_fields = {"temp", "ph", "rpm", "elapsed_ms"}
    if set(payload) != expected_fields:
        raise ValueError(
            "payload must contain exactly: temp, ph, rpm, elapsed_ms"
        )

    temperature = payload["temp"]
    ph = payload["ph"]
    rpm = payload["rpm"]
    elapsed_ms = payload["elapsed_ms"]

    if (
        isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or isinstance(ph, bool)
        or not isinstance(ph, (int, float))
    ):
        raise ValueError("temp and ph must be numbers")
    if temperature is not None and (
        isinstance(temperature, bool) or not isinstance(temperature, (int, float))
    ):
        raise ValueError("temp must be a number or null")
    if ph is not None and (isinstance(ph, bool) or not isinstance(ph, (int, float))):
        raise ValueError("ph must be a number or null")
    if isinstance(rpm, bool) or not isinstance(rpm, int):
        raise ValueError("rpm must be an integer")
    if isinstance(elapsed_ms, bool) or not isinstance(elapsed_ms, int):
        raise ValueError("elapsed_ms must be an integer")

    temperature = float(temperature)
    ph = float(ph)

    if not math.isfinite(temperature) or not math.isfinite(ph):
    temperature = float(temperature) if temperature is not None else None
    ph = float(ph) if ph is not None else None

    if (
        (temperature is not None and not math.isfinite(temperature))
        or (ph is not None and not math.isfinite(ph))
    ):
        raise ValueError("temp and ph must be finite numbers")
    if not 0 <= elapsed_ms <= MAX_ELAPSED_MS:
        raise ValueError(f"elapsed_ms must be between 0 and {MAX_ELAPSED_MS}")

    return {"temp": temperature, "ph": ph, "rpm": rpm}, elapsed_ms


def parse_status_payload(payload_bytes: bytes) -> str:
    try:
        status = payload_bytes.decode("utf-8").strip()
    except UnicodeDecodeError as error:
        raise ValueError("status payload is not valid UTF-8") from error

    if status not in STATUS_VALUES:
        raise ValueError("status payload must be 'online' or 'offline'")

    return status


def validate_sensor_ranges(values: dict[str, float | int]) -> list[str]:
    warnings = []
    for sensor, (minimum, maximum) in SENSOR_RANGES.items():
        value = values[sensor]
def validate_sensor_ranges(values: dict[str, float | int | None]) -> list[str]:
    warnings = []
    for sensor, (minimum, maximum) in SENSOR_RANGES.items():
        value = values[sensor]
        if value is None:
            continue
        if not minimum <= value <= maximum:
            warnings.append(
                f"{sensor}={value:g} is outside the expected range {minimum:g}-{maximum:g}"
            )
    return warnings


# ---------- MQTT callbacks ----------
def on_connect(client, userdata, flags, reason_code, properties):
    """Runs every time the client connects (including after a reconnect)."""

    if reason_code.is_failure:
        print(f"Connection failed: {reason_code}")
        return

    print("Connected to Mosquitto broker")

    # Subscribing here (not once at startup) means the subscription is
    # restored automatically whenever the connection is re-established.
    client.subscribe(MQTT_SUBSCRIPTIONS)
    for topic, qos in MQTT_SUBSCRIPTIONS:
        print(f"Subscribed to {topic} (QoS {qos})")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    """Runs when the connection to the broker is lost or closed."""

    global gateway_status

    gateway_status = None
    callbacks = _get_callbacks(userdata)
    if callbacks.gateway_status is not None:
        callbacks.gateway_status("unknown")

    print(f"Disconnected from broker ({reason_code}). Will retry automatically.")


def on_message(client, userdata, msg):
    """Runs every time a message arrives on a subscribed topic."""

    global gateway_status
    callbacks = _get_callbacks(userdata)

    if msg.topic == config.MQTT_STATUS_TOPIC:
        try:
            status = parse_status_payload(msg.payload)
        except ValueError as error:
            print(f"Message processing error on {msg.topic}: {error}")
            return

        gateway_status = status
        if callbacks.gateway_status is not None:
            callbacks.gateway_status(status)
        retained = " (retained)" if msg.retain else ""
        print(f"Gateway status: {status}{retained}")
        return

    if msg.topic not in (config.MQTT_SENSOR_TOPIC, config.MQTT_MOCK_TOPIC):
        print(f"Message processing error: unexpected topic {msg.topic}")
        return

    payload = msg.payload

    # CONVERTER USED
    if config.USE_SIMULATOR and msg.topic == config.MQTT_SENSOR_TOPIC:
        payload = sim_data_converter.convert_payload(payload)

    try:
        values, elapsed_ms = parse_sensor_payload(payload)
    except ValueError as error:
        print(f"Message processing error on {msg.topic}: {error}")
        return

    for warning in validate_sensor_ranges(values):
        print(f"Sensor validation warning: {warning}; reading retained")

    for sensor_type, value in values.items():
        record = {"elapsed_ms": elapsed_ms, "value": value}
        store_reading(sensor_type, record)
        if value is not None:
            data_logger.log_reading(sensor_type, record)

    if callbacks.sensor_reading is not None:
        callbacks.sensor_reading(values, elapsed_ms)

    print(
        f"[{msg.topic}] elapsed_ms={elapsed_ms}, "
        f"temp={values['temp']}, ph={values['ph']}, rpm={values['rpm']}"
    )


# ---------- Client setup ----------
def create_client():
    """Builds the MQTT client and registers callbacks. Does not connect yet."""

    new_client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=config.MQTT_CLIENT_ID,
    )

    # Only set credentials if a username has been configured
    if config.MQTT_USERNAME:
        new_client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)

    new_client.on_connect = on_connect
    new_client.on_disconnect = on_disconnect
    new_client.on_message = on_message

    # If the connection drops, wait between 1 and 30 seconds before retrying
    new_client.reconnect_delay_set(min_delay=1, max_delay=30)

    return new_client


client = create_client()


# ---------- Start / stop ----------
def start(callbacks: MqttCallbacks | SensorCallback | None = None):
    """Rebuilds the baseline, then receives messages in a background thread."""

    config.validate_mqtt_config()

    from data_analysis.analysis import stats_main

    _, reason, sensor = stats_main.update_baseline()
    print(f"Baseline: {reason}" + (f" ({sensor})" if sensor else ""))

    client.user_data_set(callbacks)

    # connect_async() does not fail if the broker is down right now.
    # The background thread keeps retrying until it succeeds.
    client.connect_async(config.MQTT_BROKER, config.MQTT_PORT, keepalive=60)
    client.loop_start()
    print("Listening for MQTT messages...")


def stop():
    """Disconnects, then saves any readings the data logger is still holding."""

    client.disconnect()
    client.loop_stop()

    data_logger.flush()
    print("MQTT client stopped")


def print_summary():
    """Prints how many readings of each type are currently in memory."""

    for sensor_type in SENSOR_TYPES:
        print(f"{sensor_type} records in memory: {len(sensor_data[sensor_type])}")


# ---------- Run directly ----------
# This section only runs for "python -m data_analysis.mqtt.client", not when another file
# imports mqtt_client, so importing it never connects or blocks.
keep_running = True


def handle_ctrl_c(signal_number, frame):
    """Called when Ctrl+C is pressed. Asks the loop below to finish."""

    global keep_running
    keep_running = False


if __name__ == "__main__":
    signal.signal(signal.SIGINT, handle_ctrl_c)

    start()

    while keep_running:
        time.sleep(1)  # keep the program alive while messages arrive

    print("\nStopping...")
    stop()
    print_summary()
