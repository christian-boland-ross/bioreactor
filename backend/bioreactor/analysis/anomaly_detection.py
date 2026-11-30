# Detects contextual and grouped (collective) anomalies in bioreactor readings.
#
# CONTEXTUAL anomaly: a single reading that is fine on its own, but wrong for
#   the situation it appears in. Here the context is the recent behaviour of the
#   same sensor, e.g. 38.5 C is a normal temperature, but not when the last
#   30 readings were all about 37.0 C.
#
# GROUPED anomaly: a run of readings that are each unremarkable, but wrong as a
#   group. Detected here:
#     - level shift   : the readings move to a new level and stay there
#     - flatline      : the readings stop changing at all (stuck sensor)
#     - drift         : the readings climb or fall steadily
#     - unstable      : the readings become much noisier than usual
#
# Use from bioreactor.analysis.stats:
#     from bioreactor.analysis import anomaly_detection
#     anomalies = anomaly_detection.check_memory()    # readings held in memory
#     anomalies = anomaly_detection.check_history()   # readings saved in the JSON file
#     anomaly_detection.print_report(anomalies)
#
# Or run this file directly:
#     python -m bioreactor.analysis.anomaly_detection
#
# Uses the standard "statistics" module (needs Python 3.10 or newer).
#
# Assumption: readings arrive at a roughly regular rate, so windows are counted
# in readings rather than in seconds. All thresholds are guesses, so tune them
# against real runs of your reactor (they could be moved into config.py).

import statistics


# ---------- Settings ----------
SENSORS = ["temp", "ph", "rpm"]

# Smallest amount of variation that counts as normal noise for each sensor.
# Stops tiny wobbles being flagged when a sensor is very steady.
MIN_SCALE = {"temp": 0.1, "ph": 0.02, "rpm": 5.0}

MIN_READINGS = 40        # do not analyse fewer readings than this

# Contextual (point) anomalies
LOCAL_WINDOW = 30        # how many recent normal readings form the context
MIN_CONTEXT = 5          # readings needed before checking can start
Z_LIMIT = 4.0            # how many "robust standard deviations" away is anomalous
SHIFT_AFTER = 5          # this many odd readings in a row = a level shift, not spikes

# Flatline: readings that change by no more than this over FLATLINE_N readings
FLATLINE_N = 20
FLAT_EPS = {"temp": 0.0, "ph": 0.0, "rpm": 0.0}

# Drift: a straight-line trend over DRIFT_N readings that changes the value by
# at least DRIFT_LIMIT, and fits a straight line well (R squared)
DRIFT_N = 30
DRIFT_LIMIT = {"temp": 1.0, "ph": 0.3, "rpm": 50.0}
DRIFT_MIN_R2 = 0.8

# Unstable: the spread inside a window is this many times the typical spread
VARIANCE_WINDOW = 20
VARIANCE_RATIO = 3.0


# ---------- Small maths helpers ----------
def robust_spread(values):
    """Spread that a single spike cannot inflate (MAD scaled to match a SD)."""

    typical = statistics.median(values)
    return 1.4826 * statistics.median([abs(v - typical) for v in values])


def linear_fit(values):
    """Fits a straight line to the values. Returns (slope per reading, R squared)."""

    positions = list(range(len(values)))
    slope, _ = statistics.linear_regression(positions, values)

    # correlation() refuses input that never changes, and a flat line has no trend
    try:
        r_squared = statistics.correlation(positions, values) ** 2
    except statistics.StatisticsError:
        r_squared = 0.0

    return slope, r_squared


def merge_ranges(ranges):
    """Joins overlapping or touching (start, end) index ranges into single ranges."""

    merged = []

    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))

    return merged


def overlaps(range_a, range_b):
    return range_a[0] <= range_b[1] and range_b[0] <= range_a[1]


def reading_time(reading):
    if "elapsed_ms" in reading:
        return f"{reading['elapsed_ms']} ms"

    return str(reading.get("timestamp", "unknown"))


# ---------- Contextual anomalies (and level shifts) ----------
def find_contextual(values, sensor):
    """Compares each reading with the recent normal readings before it.

    Returns (points, shifts):
      points : list of (index, z_score, typical_value) for isolated odd readings
      shifts : list of (start, end, old_level, new_level) where the readings
               stayed odd for SHIFT_AFTER readings in a row
    """

    points = []
    shifts = []

    baseline = []   # recent readings judged normal (the context)
    run = []        # odd readings in a row: (index, z_score, typical_value)
    scale_floor = MIN_SCALE[sensor]

    for i, value in enumerate(values):
        if len(baseline) < MIN_CONTEXT:
            baseline.append(value)
            continue

        typical = statistics.median(baseline)
        # MAD = median absolute deviation. Unlike the standard deviation, one
        # spike in the context barely changes it. 1.4826 makes it comparable to a SD.
        mad = statistics.median([abs(b - typical) for b in baseline])
        scale = max(1.4826 * mad, scale_floor)
        z_score = (value - typical) / scale

        if abs(z_score) > Z_LIMIT:
            run.append((i, z_score, typical))

            tail = run[-SHIFT_AFTER:]
            same_side = all(t[1] > 0 for t in tail) or all(t[1] < 0 for t in tail)

            if len(run) >= SHIFT_AFTER and same_side:
                # The readings are not coming back: the level has changed.
                # (Odd readings that alternate up and down are noise, not a shift.)
                points.extend(run[:-SHIFT_AFTER])
                new_values = [values[j] for j, _, _ in tail]
                shifts.append((tail[0][0], i, typical, statistics.median(new_values)))
                baseline = new_values
                run = []
        else:
            # Any shorter run of odd readings was just isolated spikes
            points.extend(run)
            run = []

            baseline.append(value)
            if len(baseline) > LOCAL_WINDOW:
                baseline.pop(0)

    points.extend(run)  # odd readings still pending at the end of the data

    return points, shifts


# ---------- Grouped anomalies ----------
def find_flatlines(values, sensor):
    """Finds stretches where the sensor has stopped changing."""

    ranges = []

    for start in range(len(values) - FLATLINE_N + 1):
        window = values[start:start + FLATLINE_N]

        if max(window) - min(window) <= FLAT_EPS[sensor]:
            ranges.append((start, start + FLATLINE_N - 1))

    return merge_ranges(ranges)


def find_drifts(values, sensor):
    """Finds stretches that follow a steady upward or downward trend."""

    ranges = []

    for start in range(len(values) - DRIFT_N + 1):
        window = values[start:start + DRIFT_N]
        slope, r_squared = linear_fit(window)
        total_change = slope * (DRIFT_N - 1)

        if abs(total_change) >= DRIFT_LIMIT[sensor] and r_squared >= DRIFT_MIN_R2:
            ranges.append((start, start + DRIFT_N - 1))

    return merge_ranges(ranges)


def find_unstable(values, sensor):
    """Finds stretches much noisier than the sensor's typical behaviour."""

    if len(values) < VARIANCE_WINDOW:
        return []

    spreads = []
    for start in range(len(values) - VARIANCE_WINDOW + 1):
        spreads.append(robust_spread(values[start:start + VARIANCE_WINDOW]))

    typical_spread = max(statistics.median(spreads), MIN_SCALE[sensor] * 0.5)
    limit = VARIANCE_RATIO * typical_spread

    ranges = []
    for start, spread in enumerate(spreads):
        if spread > limit:
            ranges.append((start, start + VARIANCE_WINDOW - 1))

    return merge_ranges(ranges)


# ---------- Putting it together ----------
def analyse_sensor(sensor, readings):
    """Looks for every kind of anomaly in one sensor's readings.

    readings is a list of {"elapsed_ms": ..., "value": ...} dictionaries,
    oldest first, as returned by the MQTT client or stored in the log file.
    Older log records with a "timestamp" field are also supported.
    Returns a list of anomaly dictionaries (see add() below).
    """

    if sensor not in MIN_SCALE or len(readings) < MIN_READINGS:
        return []

    values = [r["value"] for r in readings]
    results = []

    def add(kind, label, start, end, detail):
        results.append({
            "sensor": sensor,
            "kind": kind,                      # "contextual" or "grouped"
            "type": label,
            "start_index": start,
            "end_index": end,
            "start_time": reading_time(readings[start]),
            "end_time": reading_time(readings[end]),
            "detail": detail,
        })

    points, shifts = find_contextual(values, sensor)
    drift_ranges = find_drifts(values, sensor)

    # A shift is not real if it is just the baseline lagging behind a drift
    shifts = [sh for sh in shifts if not any(overlaps((sh[0], sh[1]), d) for d in drift_ranges)]
    shift_ranges = [(sh[0], sh[1]) for sh in shifts]

    # A noisy stretch also makes a window look odd, so skip shifts and drifts
    unstable_ranges = [
        u for u in find_unstable(values, sensor)
        if not any(overlaps(u, other) for other in shift_ranges + drift_ranges)
    ]

    # Single odd readings inside a drift or noisy stretch belong to that group
    group_ranges = drift_ranges + unstable_ranges
    points = [p for p in points if not any(overlaps((p[0], p[0]), g) for g in group_ranges)]

    for i, z_score, typical in points:
        add("contextual", "out of context", i, i,
            f"{values[i]:.2f} when recent readings were about {typical:.2f} "
            f"({z_score:+.1f} robust SDs)")

    for start, end, old_level, new_level in shifts:
        add("grouped", "level shift", start, end,
            f"level moved from about {old_level:.2f} to {new_level:.2f}")

    for start, end in drift_ranges:
        change = values[end] - values[start]
        add("grouped", "drift", start, end,
            f"steady trend, net change {change:+.2f} over {end - start + 1} readings")

    for start, end in find_flatlines(values, sensor):
        add("grouped", "flatline", start, end,
            f"no change at all for {end - start + 1} readings "
            f"(stuck at {values[start]:.2f}), sensor may be stuck or disconnected")

    for start, end in unstable_ranges:
        add("grouped", "unstable", start, end,
            f"readings far noisier than usual over {end - start + 1} readings")

    results.sort(key=lambda a: a["start_index"])
    return results


def check_memory():
    """Checks the readings currently held in memory by mqtt_client.py."""

    from bioreactor.mqtt import client as mqtt_client

    anomalies = []
    for sensor in SENSORS:
        anomalies.extend(analyse_sensor(sensor, mqtt_client.get_readings(sensor)))

    return anomalies


def check_history():
    """Checks every reading saved in the JSON log file."""

    from bioreactor.mqtt import data_logger

    data_logger.flush()  # make sure readings still waiting in the batch are included
    saved = data_logger.load_log_file()

    anomalies = []
    for sensor in SENSORS:
        anomalies.extend(analyse_sensor(sensor, saved.get(sensor, [])))

    return anomalies


def print_report(anomalies):
    """Prints the anomalies in a readable form."""

    if not anomalies:
        print("No anomalies found.")
        return

    for a in anomalies:
        if a["start_index"] == a["end_index"]:
            where = f"[{a['start_time']}]"
        else:
            where = f"[{a['start_time']} -> {a['end_time']}]"

        print(f"{a['sensor'].upper():5} {a['kind']:10} {a['type']:14} {where}")
        print(f"      {a['detail']}")


# ---------- Run directly ----------
if __name__ == "__main__":
    print("Anomalies in saved history:")
    print_report(check_history())
