# Detects sustained shifts with EWMA control limits.

import math

SENSORS = ["temp", "ph", "rpm"]

# How much weight each new reading gets (between 0 and 1).
#   smaller = smoother: finds small, slow shifts, but reacts slowly
#   larger  = more like looking at single readings: reacts faster to big shifts
LAMBDA = {"temp": 0.2, "ph": 0.2, "rpm": 0.2}

# How many EWMA standard deviations from the centre counts as an anomaly.
#   larger = fewer false alarms, but small shifts are missed
LIMIT_SIGMAS = {"temp": 3.5, "ph": 7.0, "rpm": 3.5}


def ewma_scores(values, center, spread, sensor):
    """Distance of the EWMA from the centre for every reading, in EWMA standard deviations."""

    weight = LAMBDA[sensor]
    ewma_sd = spread * math.sqrt(weight / (2 - weight))

    scores = []
    ewma = center

    for value in values:
        ewma = weight * value + (1 - weight) * ewma
        scores.append((ewma - center) / ewma_sd)

    return scores


def find_stretches(scores, limit):
    """Returns (start, end, highest score) for each run of scores above the limit."""

    stretches = []
    start = None
    highest = 0.0

    for i, score in enumerate(scores):
        if score > limit:
            if start is None:
                start = i
                highest = score
            highest = max(highest, score)
        elif start is not None:
            stretches.append((start, i - 1, highest))
            start = None

    if start is not None:
        stretches.append((start, len(scores) - 1, highest))

    return stretches


def make_anomaly(rows, sensor, method, start, end, score):
    return {
        "index": start,
        "elapsed_ms": rows[start]["elapsed_ms"],
        "end_index": end,
        "end_elapsed_ms": rows[end]["elapsed_ms"],
        "sensor": sensor,
        "method": method,
        "score": score,
    }


def start_index(anomaly):
    return anomaly["index"]


def find_collective_anomalies(rows, baseline):
    """Returns a list of collective anomalies found in the rows, oldest first."""

    anomalies = []

    for sensor in SENSORS:
        values = [row[sensor] for row in rows]
        stats = baseline["variables"][sensor]

        # The MAD is about 0.6745 x the standard deviation, so this is the usual spread
        spread = stats["mad"] / 0.6745

        scores = ewma_scores(values, stats["median"], spread, sensor)
        opposite_scores = [-score for score in scores]
        limit = LIMIT_SIGMAS[sensor]

        for start, end, highest in find_stretches(scores, limit):
            anomalies.append(make_anomaly(rows, sensor, "ewma shift up", start, end, highest))

        for start, end, highest in find_stretches(opposite_scores, limit):
            anomalies.append(make_anomaly(rows, sensor, "ewma shift down", start, end, highest))

    anomalies.sort(key=start_index)
    return anomalies