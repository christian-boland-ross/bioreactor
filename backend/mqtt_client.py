# Receives bioreactor sensor readings from the Mosquitto broker over MQTT.
#
# Every valid reading is:
#   1. stored in a capped list in memory   (read by statistics.py)
#   2. passed to data_logger.py            (saved to a JSON file)
#
# Use from main.py:
#     import mqtt_client
#     mqtt_client.start()      # connects in the background and returns straight away
#     ...
#     mqtt_client.stop()
#
# Or run this file directly to just watch the incoming data:
#     python mqtt_client.py

import json
import math
import signal
import time

import paho.mqtt.client as mqtt

import config
import data_logger


# ---------- In-memory storage ----------
# The sensor names we accept. The "type" field in each message must be one of these.
SENSOR_TYPES = ["temp", "ph", "rpm", "elapsed_time"]

# One list of readings per sensor, e.g. sensor_data["ph"] is a list of
# {"timestamp": ..., "value": ...} dictionaries, oldest first.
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
def parse_json(payload_bytes):
    """Converts the raw message into Python data, or None if it is not valid JSON."""

    text = payload_bytes.decode("utf-8", errors="replace")

    # A try/except is needed here: there is no way to check in advance
    # whether text is valid JSON, other than trying to read it.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def extract_reading(data):
    """Checks the message is what we expect.

    Returns (sensor_type, record) if it is valid.
    Prints the problem and returns (None, None) if it is not.
    """

    if not isinstance(data, dict):
        print("Message processing error: message is not a JSON object")
        return None, None

    for field in ["type", "value", "timestamp"]:
        if field not in data:
            print(f"Message processing error: missing field '{field}'")
            return None, None

    sensor_type = data["type"]
    value = data["value"]

    if not isinstance(sensor_type, str):
        print("Message processing error: 'type' must be text")
        return None, None

    # Must be a real number (True/False count as numbers in Python, so exclude them)
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)

    if not is_number or not math.isfinite(value):
        print(f"Message processing error: 'value' is not a usable number: {value}")
        return None, None

    sensor_type = sensor_type.lower()

    if sensor_type not in sensor_data:
        print(f"Unknown data type: {sensor_type}")
        return None, None

    record = {
        "timestamp": data["timestamp"],
        "value": float(value),
    }

    return sensor_type, record


# ---------- MQTT callbacks ----------
def on_connect(client, userdata, flags, reason_code, properties):
    """Runs every time the client connects (including after a reconnect)."""

    if reason_code.is_failure:
        print(f"Connection failed: {reason_code}")
        return

    print("Connected to Mosquitto broker")

    # Subscribing here (not once at startup) means the subscription is
    # restored automatically whenever the connection is re-established.
    client.subscribe(config.MQTT_TOPIC, qos=1)
    print(f"Subscribed to: {config.MQTT_TOPIC}")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    """Runs when the connection to the broker is lost or closed."""

    print(f"Disconnected from broker ({reason_code}). Will retry automatically.")


def on_message(client, userdata, msg):
    """Runs every time a message arrives on a subscribed topic."""

    # Step 1: read and check the message
    data = parse_json(msg.payload)

    if data is None:
        print("Message processing error: message is not valid JSON")
        return

    sensor_type, record = extract_reading(data)

    if sensor_type is None:
        return

    # Step 2: keep it in memory for statistics.py
    store_reading(sensor_type, record)

    # Step 3: hand it to the data logger to save permanently
    data_logger.log_reading(sensor_type, record)

    print(f"[{record['timestamp']}] {sensor_type.upper()}: {record['value']}") # testing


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
def start():
    """Connects to the broker and receives messages in a background thread."""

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
# This section only runs for "python mqtt_client.py", not when another file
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
