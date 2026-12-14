# Stores settings for the project: broker address, topics, credentials, limits.

import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

ROOT_ENV_PATH = Path(__file__).resolve().parents[3] / ".env"
ROOT_ENV = dotenv_values(ROOT_ENV_PATH)
load_dotenv(ROOT_ENV_PATH)


# ---------- MQTT connection ----------
MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")

# An empty client ID ("") lets the broker assign one automatically
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "")

MQTT_SENSOR_TOPIC = ROOT_ENV.get("MQTT_SENSOR_TOPIC", "bioreactor/sensors/data")
MQTT_STATUS_TOPIC = os.getenv("MQTT_STATUS_TOPIC", "bioreactor/status")
MQTT_MOCK_TOPIC = os.getenv(
    "MQTT_MOCK_TOPIC",
    "bioreactor/mock/esp32-to-broker/sensors/data",
)

# Set to "true" in .env when using the university simulator, whose payloads
# need converting to the reference format.
USE_SIMULATOR = os.getenv("USE_SIMULATOR", "false").lower() == "true"
NOFAULTS = ROOT_ENV.get("NOFAULTS", "false").lower() == "true"

MAX_RECORDS_PER_SENSOR = int(os.getenv("MAX_RECORDS_PER_SENSOR", 10000))


# ---------- Persistent storage (used by data_logger.py) ----------
SENSOR_LOG_PATH = os.getenv("LOG_FILE_PATH", "data/sensor_log.json")
BASELINE_LOG_PATH = os.getenv(
    "BASELINE_LOG_PATH",
    str(Path(__file__).resolve().parents[2] / "data" / "baseline_log.json"),
)


def get_log_file_path():
    """Returns the output log path selected by the NOFAULTS setting."""

    return BASELINE_LOG_PATH if NOFAULTS else SENSOR_LOG_PATH


# Keep the selected path available to callers that display the active log.
LOG_FILE_PATH = get_log_file_path()

# Readings are saved to disk in batches of this size.
# 1 = save after every reading (safest, but writes to disk most often).
LOG_FLUSH_EVERY = int(os.getenv("LOG_FLUSH_EVERY", 10))


def validate_mqtt_config():
    if not MQTT_BROKER:
        raise ValueError("MQTT_BROKER address is not configured in .env")
