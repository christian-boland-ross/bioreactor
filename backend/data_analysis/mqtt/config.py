# Stores settings for the project: broker address, topics, credentials, limits.

import os
from dotenv import load_dotenv

# Load the lines in .env into environment variables
load_dotenv()


# ---------- MQTT connection ----------
MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")

# An empty client ID ("") lets the broker assign one automatically
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "")

MQTT_SENSOR_TOPIC = os.getenv("MQTT_SENSOR_TOPIC", "bioreactor/sensors/data")
MQTT_STATUS_TOPIC = os.getenv("MQTT_STATUS_TOPIC", "bioreactor/status")
MQTT_MOCK_TOPIC = os.getenv(
    "MQTT_MOCK_TOPIC",
    "bioreactor/mock/esp32-to-broker/sensors/data",
)

# Set to "true" in .env when using the university simulator, whose payloads
# need converting to the reference format.
USE_SIMULATOR = os.getenv("USE_SIMULATOR", "false").lower() == "true"

MAX_RECORDS_PER_SENSOR = int(os.getenv("MAX_RECORDS_PER_SENSOR", 10000))


# ---------- Persistent storage (used by data_logger.py) ----------
# The JSON file that every reading is saved to permanently
LOG_FILE_PATH = os.getenv("LOG_FILE_PATH", "data/sensor_log.json")

# Readings are saved to disk in batches of this size.
# 1 = save after every reading (safest, but writes to disk most often).
LOG_FLUSH_EVERY = int(os.getenv("LOG_FLUSH_EVERY", 10))


def validate_mqtt_config():
    if not MQTT_BROKER:
        raise ValueError("MQTT_BROKER address is not configured in .env")
