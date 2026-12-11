# Finds collective anomalies: groups of readings that are wrong as a group,
# even though each reading on its own looks acceptable.
#
# Method: EWMA (exponentially weighted moving average) control chart
#   The EWMA is a smoothed version of the readings. Each new reading is mixed into
#   the running value, so recent readings count most:
#       ewma = LAMBDA x new reading + (1 - LAMBDA) x previous ewma
#   Random noise averages out, so the EWMA stays close to the baseline centre. If
#   the readings stay a little too high or too low for a while (a sustained shift or a
#   drift), the EWMA moves away from the centre, even though no single reading is odd.
#   It is flagged while it is further from the centre than the control limit:
#       limit = LIMIT_SIGMAS x spread x sqrt(LAMBDA / (2 - LAMBDA))
#   The square root is the standard deviation of the EWMA relative to the standard
#   deviation of single readings: the smoother the EWMA, the narrower its limits.
#
# The centre and spread come from the baseline (the median, and the MAD turned into
# a standard deviation). The EWMA starts at the centre at the first row it is given.
#
# This file does not collect data or build the baseline. It is given rows and a
# baseline (see baseline.py). Each anomaly is a dictionary:
#     {"index": first row, "elapsed_ms": time of the first row,
#      "end_index": last row, "end_elapsed_ms": time of the last row,
#      "sensor": "temp" / "ph" / "rpm", "method": "ewma shift up" / "ewma shift down",
#      "score": the largest distance of the EWMA from the centre, in EWMA standard deviations}
#
# The readings are assumed to arrive at a roughly regular rate.
# Both settings are starting guesses and are set for each sensor. Tune them on real runs.

import math

SENSORS = ["temp", "ph", "rpm"]

# How much weight each new reading gets (between 0 and 1).
#   smaller = smoother: finds small, slow shifts, but reacts slowly
#   larger  = more like looking at single readings: reacts faster to big shifts
LAMBDA = {"temp": 0.2, "ph": 0.2, "rpm": 0.2}

# How many EWMA standard deviations from the centre counts as an anomaly.
#   larger = fewer false alarms, but small shifts are missed
LIMIT_SIGMAS = {"temp": 3.5, "ph": 3.5, "rpm": 3.5}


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

    # A stretch that is still going at the end of the data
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