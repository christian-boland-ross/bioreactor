# Collects the sensor readings and runs the statistical analysis on them.
#
# Readings come from two places:
#     client.py       the most recent readings, held in memory
#     data_logger.py  every reading saved in the JSON log file
#
# They are joined into rows, one per moment:
#     {"elapsed_ms": 1000, "temp": 25.1, "ph": 6.8, "rpm": 1200.0}
# and passed to baseline.py and point_detection.py.
#
# Run this file directly to build a baseline from the saved history and check it:
#     python -m data_analysis.analysis.stats_main

import json
from pathlib import Path
from pprint import pprint

from data_analysis.analysis import baseline, collective_detection, contextual_detection, point_detection
from data_analysis.mqtt import client as mqtt_client
from data_analysis.mqtt import data_logger

BASELINE_LOG_PATH = Path(__file__).resolve().parents[2] / "data" / "baseline_log.json"


# ---------- Getting the data ----------
def get_values(sensor_type):
    """Returns just the values stored in memory for one sensor, oldest reading first."""

    readings = mqtt_client.get_readings(sensor_type)
    values = []

    for reading in readings:
        values.append(reading["value"])

    return values


def build_rows(readings):
    """Joins {sensor: [{"elapsed_ms": ..., "value": ...}, ...]} into one row per moment.

    client.py stores the three values of a message together, so the three lists
    line up by position. A row is skipped if the times of its three values differ.
    """

    count = min(len(readings["temp"]), len(readings["ph"]), len(readings["rpm"]))

    rows = []
    for i in range(count):
        temp = readings["temp"][i]
        ph = readings["ph"][i]
        rpm = readings["rpm"][i]

        if not temp["elapsed_ms"] == ph["elapsed_ms"] == rpm["elapsed_ms"]:
            continue

        if temp["value"] is None or ph["value"] is None or rpm["value"] is None:
            continue

        rows.append({
            "elapsed_ms": temp["elapsed_ms"],
            "temp": float(temp["value"]),
            "ph": float(ph["value"]),
            "rpm": float(rpm["value"]),
        })

    return rows


def get_memory_rows():
    """Rows from the readings currently held in memory by client.py."""

    readings = {}
    for sensor in mqtt_client.SENSOR_TYPES:
        readings[sensor] = mqtt_client.get_readings(sensor)

    return build_rows(readings)


def get_history_rows():
    """Rows from every reading saved in the JSON log file."""

    data_logger.flush()  # include readings still waiting to be saved
    saved = data_logger.load_log_file()

    readings = {}
    for sensor in mqtt_client.SENSOR_TYPES:
        readings[sensor] = saved.get(sensor, [])

    return build_rows(readings)


def get_nofault_rows():
    """Rows from the saved no-fault training dataset."""

    if BASELINE_LOG_PATH.exists():
        with BASELINE_LOG_PATH.open("r", encoding="utf-8") as file:
            saved = json.load(file)
    else:
        saved = {}

    readings = {
        sensor: saved.get(sensor, [])
        for sensor in mqtt_client.SENSOR_TYPES
    }
    return build_rows(readings)


# ---------- Analysis ----------
def update_baseline(force=False):
    """Train from this session's live rows or the no-fault dataset as fallback."""

    memory_rows = get_memory_rows()
    rows = memory_rows
    if len(memory_rows) < baseline.MIN_TRAIN_ROWS:
        rows = get_nofault_rows()

    result = baseline.update_baseline(rows, force)
    if result[0]:
        print("Baseline updated:")
        pprint(baseline.get_baseline())
    return result


def check_rows(rows):
    """Finds the point, contextual and collective anomalies in the rows.

    Returns [] if there is no baseline yet.
    """

    current = baseline.get_baseline()

    if current is None:
        return []

    anomalies = point_detection.find_point_anomalies(rows, current)
    anomalies += contextual_detection.find_contextual_anomalies(rows, current)
    anomalies += collective_detection.find_collective_anomalies(rows, current)

    return anomalies


def check_memory():
    """Checks the readings held in memory."""

    return check_rows(get_memory_rows())


def check_history():
    """Checks every saved reading."""

    return check_rows(get_history_rows())


def print_anomalies(anomalies):
    """Prints the anomalies in a readable form."""

    if len(anomalies) == 0:
        print("No anomalies found.")
        return

    for a in anomalies:
        # Collective anomalies cover a stretch of readings, the others a single reading
        end_ms = a.get("end_elapsed_ms", a["elapsed_ms"])
        print(f"{a['elapsed_ms']} -> {end_ms} ms  {a['sensor']:5} {a['method']:19} score {a['score']:.1f}")


# ---------- Run directly ----------
if __name__ == "__main__":
    updated, reason, sensor = update_baseline()
    print(f"Baseline: {reason}" + (f" ({sensor})" if sensor else ""))

    print_anomalies(check_history())
