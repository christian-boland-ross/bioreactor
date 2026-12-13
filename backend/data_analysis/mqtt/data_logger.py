# Saves sensor readings permanently to a JSON file.

# The log file contains one list per sensor:
# {
#     "temp": [{"elapsed_ms": 1000, "value": 25.4}, ...],
#     "ph":   [{"elapsed_ms": 1000, "value": 6.8}, ...],
#     "rpm":  [{"elapsed_ms": 1000, "value": 1200}, ...],
#     ...
# }

import json
import os
import threading

from . import config


# Readings that have arrived but are not yet written to the file
pending_readings = {}
pending_count = 0

# Stops two threads (the MQTT thread and the main thread) changing the
# pending readings or the file at the same moment
lock = threading.RLock()


def log_reading(sensor_type, record):
    """Adds one reading to the batch. Saves the batch once it is big enough."""

    global pending_count

    with lock:
        if sensor_type not in pending_readings:
            pending_readings[sensor_type] = []

        pending_readings[sensor_type].append(record)
        pending_count += 1

        if pending_count >= config.LOG_FLUSH_EVERY:
            flush()


def flush():
    """
    Writes all pending readings to the JSON file, then clears the batch.
    Also call this when the program stops, so the last few readings are saved.
    """

    global pending_count

    with lock:
        if pending_count == 0:
            return

        # Load what is already saved, add the new readings, save it all back
        saved_data = load_log_file()

        for sensor_type, records in pending_readings.items():
            if sensor_type not in saved_data:
                saved_data[sensor_type] = []

            saved_data[sensor_type].extend(records)

        # print(f"Saved {pending_count} readings to {config.LOG_FILE_PATH}") # testing

        write_log_file(saved_data)

        pending_readings.clear()
        pending_count = 0


def load_log_file():
    """Returns the saved data as a dictionary ({} if there is nothing saved yet)."""

    if not os.path.exists(config.LOG_FILE_PATH):
        return {}

    with open(config.LOG_FILE_PATH, "r", encoding="utf-8") as file:
        text = file.read()

    if text.strip() == "":
        return {}
    
    # checking whether the text is valid json 
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data = None

    if not isinstance(data, dict):
        set_aside_damaged_file()
        return {}

    return data


def set_aside_damaged_file():
    """Renames an unreadable log file so it is kept, not overwritten."""

    damaged_path = config.LOG_FILE_PATH + ".damaged"
    os.replace(config.LOG_FILE_PATH, damaged_path)
    print(f"Log file could not be read. Kept a copy at: {damaged_path}")


def write_log_file(data):
    """Saves the data to the JSON file.

    It is written to a temporary file first and then swapped into place,
    so a crash part-way through cannot leave a half-written log file.
    """

    folder = os.path.dirname(config.LOG_FILE_PATH)
    if folder != "":
        os.makedirs(folder, exist_ok=True)

    temporary_path = config.LOG_FILE_PATH + ".tmp"

    with open(temporary_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)

    os.replace(temporary_path, config.LOG_FILE_PATH)
