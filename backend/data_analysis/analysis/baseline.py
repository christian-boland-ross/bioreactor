# Calculates the baseline: statistics that describe normal operation.
#
# This file does not collect any data. stats_main.py passes in "rows", a list of
# dictionaries with one row per moment, oldest first:
#     {"elapsed_ms": 1000, "temp": 25.1, "ph": 6.8, "rpm": 1200.0}
#
# The baseline holds, for each variable (temp, ph, rpm):
#     mean, standard deviation, variance, median, MAD, IQR and control limits
# and for all variables together:
#     the means, the covariance matrix (and its inverse) and regression coefficients
#     (each variable predicted from the other two)
#
# Only readings that are suitable for training are used:
#     1. readings inside the physical range of the sensors
#     2. readings that point_detection.py does not flag as anomalies
#
# The baseline is rebuilt with update_baseline(), which refuses to update when the
# new baseline does not look like normal operation (see the settings below).
#
# Uses only the standard "statistics" module (needs Python 3.10 or newer).
# All settings are starting guesses: tune them against real runs of your reactor.

import math
import statistics

from data_analysis.analysis import point_detection


# ---------- Settings ----------
SENSORS = ["temp", "ph", "rpm"]

# Readings outside these ranges are impossible and never used for training
# (same values as SENSOR_RANGES in client.py)
PHYSICAL_RANGES = {"temp": (20.0, 40.0), "ph": (3.0, 7.5), "rpm": (500, 1500)}

# Smallest standard deviation counted as normal noise for each sensor.
# Stops a very steady sensor giving a spread of zero (which breaks the
# modified z-score and the covariance matrix).
MIN_SD = {"temp": 0.1, "ph": 0.02, "rpm": 5.0}

MIN_TRAIN_ROWS = 50          # fewest readings a baseline can be built from
CONTROL_LIMIT_SDS = 3        # control limits are the mean +/- this many standard deviations

# Updating the baseline
TRAIN_WINDOW = 2000          # only the most recent readings are used
MIN_TRAIN_FRACTION = 0.8     # refuse to update if over 20 % of readings looked abnormal
MAX_MEDIAN_SHIFT = 3         # refuse to update if a median moved by more than this many MADs

# Reason codes returned by update_baseline()
REASON_UPDATED = "updated"
REASON_INSUFFICIENT = "insufficient"   # too few suitable readings
REASON_ABNORMAL = "abnormal"           # too many recent readings looked abnormal
REASON_SHIFTED = "shifted"             # a sensor moved too far from the current baseline


# The baseline in use (None until one has been built)
current_baseline = None


# ---------- Matrix helpers ----------
def covariance_matrix(columns):
    """Covariance matrix of the three sensors. columns is {sensor: [values]}."""

    matrix = []
    for sensor_a in SENSORS:
        row = []
        for sensor_b in SENSORS:
            row.append(statistics.covariance(columns[sensor_a], columns[sensor_b]))
        matrix.append(row)

    # A variance below the noise floor would make the matrix impossible to invert
    for i, sensor in enumerate(SENSORS):
        matrix[i][i] = max(matrix[i][i], MIN_SD[sensor] ** 2)

    return matrix


def invert_matrix(matrix):
    """Inverts a square matrix (Gauss-Jordan). Raises ValueError if it cannot be inverted."""

    size = len(matrix)

    # Put the identity matrix next to the matrix, then reduce the left side to the identity
    work = []
    for i in range(size):
        identity_row = [1.0 if i == j else 0.0 for j in range(size)]
        work.append([float(v) for v in matrix[i]] + identity_row)

    for col in range(size):
        # Use the row with the largest number in this column (more accurate)
        best = col
        for r in range(col, size):
            if abs(work[r][col]) > abs(work[best][col]):
                best = r

        if abs(work[best][col]) < 1e-12:
            raise ValueError("matrix cannot be inverted")

        work[col], work[best] = work[best], work[col]

        pivot = work[col][col]
        work[col] = [v / pivot for v in work[col]]

        for r in range(size):
            if r != col:
                factor = work[r][col]
                work[r] = [v - factor * c for v, c in zip(work[r], work[col])]

    return [row[size:] for row in work]


def fit_regressions(means, covariance):
    """Predicts each variable from the other two (ordinary least squares).

    Uses the covariances directly:
        coefficients = inverse(covariance of predictors) x (covariance of predictors with target)
        intercept    = mean of target - sum(coefficient x mean of predictor)

    Returns {target: {"intercept": ..., "coefficients": {predictor: ...}, "residual_sd": ...}}.
    The residual SD is the spread of (actual - predicted) in the training data, which is
    the part of the target's variance the regression does not explain.
    """

    regressions = {}

    for t, target in enumerate(SENSORS):
        others = [i for i in range(len(SENSORS)) if i != t]

        others_covariance = [[covariance[i][j] for j in others] for i in others]
        with_target = [covariance[i][t] for i in others]
        inverse = invert_matrix(others_covariance)

        coefficients = {}
        intercept = means[t]
        explained = 0.0   # the part of the target's variance that the predictors explain
        for row, i, cross in zip(inverse, others, with_target):
            coefficient = sum(a * b for a, b in zip(row, with_target))
            coefficients[SENSORS[i]] = coefficient
            intercept -= coefficient * means[i]
            explained += coefficient * cross

        unexplained = max(covariance[t][t] - explained, 0.0)

        regressions[target] = {
            "intercept": intercept,
            "coefficients": coefficients,
            "residual_sd": max(math.sqrt(unexplained), MIN_SD[target]),
        }

    return regressions


# ---------- Calculating the baseline ----------
def describe_variable(sensor, values):
    """Statistics for one variable."""

    mean = statistics.mean(values)
    sd = statistics.stdev(values)
    q1, median, q3 = statistics.quantiles(values, n=4, method="inclusive")

    # MAD = median absolute deviation. For normal data it is about 0.6745 x the SD.
    mad = statistics.median([abs(v - median) for v in values])
    mad = max(mad, 0.6745 * MIN_SD[sensor])

    return {
        "mean": mean,
        "sd": sd,
        "variance": statistics.variance(values),
        "median": median,
        "mad": mad,
        "iqr": q3 - q1,
        "lower_control_limit": mean - CONTROL_LIMIT_SDS * sd,
        "upper_control_limit": mean + CONTROL_LIMIT_SDS * sd,
    }


def calculate_baseline(rows):
    """Calculates the baseline from these rows exactly as they are.

    Returns None if there are too few rows or the covariance matrix cannot be inverted.
    """

    if len(rows) < MIN_TRAIN_ROWS:
        return None

    columns = {}
    for sensor in SENSORS:
        columns[sensor] = [row[sensor] for row in rows]

    variables = {}
    for sensor in SENSORS:
        variables[sensor] = describe_variable(sensor, columns[sensor])

    means = [variables[sensor]["mean"] for sensor in SENSORS]
    covariance = covariance_matrix(columns)

    try:
        inverse_covariance = invert_matrix(covariance)
        regressions = fit_regressions(means, covariance)
    except ValueError:
        return None

    return {
        "training_rows": len(rows),
        "variables": variables,
        "means": means,
        "covariance": covariance,
        "inverse_covariance": inverse_covariance,
        "regressions": regressions,
    }


def is_plausible(row):
    """True if every value is inside the physical range of its sensor."""

    for sensor in SENSORS:
        low, high = PHYSICAL_RANGES[sensor]
        if not low <= row[sensor] <= high:
            return False

    return True


def build_baseline(rows):
    """Builds a baseline from the rows that are suitable for training.

    1. Impossible readings are removed.
    2. A first baseline is calculated, and point_detection finds the readings
       that do not fit it.
    3. Those readings are removed and the final baseline is calculated.

    The result also holds "training_fraction", the share of the given rows that
    were used. Returns None if there are not enough suitable rows.
    """

    plausible = [row for row in rows if is_plausible(row)]

    first = calculate_baseline(plausible)
    if first is None:
        return None

    flagged = set()
    for anomaly in point_detection.find_point_anomalies(plausible, first):
        flagged.add(anomaly["index"])

    training = []
    for i, row in enumerate(plausible):
        if i not in flagged:
            training.append(row)

    final = calculate_baseline(training)
    if final is None:
        return None

    final["training_fraction"] = len(training) / len(rows)
    return final


# ---------- Updating ----------
def update_baseline(rows, force=False):
    """Rebuilds the baseline from the most recent rows, if the result looks sound.

    force=True skips the two checks (use it after a deliberate change of setpoint).
    Returns (updated, reason, sensor):
        reason is one of the REASON_ codes
        sensor is the sensor that moved (only for REASON_SHIFTED), otherwise None
    """

    global current_baseline

    recent = rows[-TRAIN_WINDOW:]
    new_baseline = build_baseline(recent)

    if new_baseline is None:
        return False, REASON_INSUFFICIENT, None

    if not force:
        if new_baseline["training_fraction"] < MIN_TRAIN_FRACTION:
            return False, REASON_ABNORMAL, None

        if current_baseline is not None:
            for sensor in SENSORS:
                old = current_baseline["variables"][sensor]
                new = new_baseline["variables"][sensor]
                if abs(new["median"] - old["median"]) / old["mad"] > MAX_MEDIAN_SHIFT:
                    return False, REASON_SHIFTED, sensor

    # The span of history this baseline was trained on
    new_baseline["training_window"] = {
        "from_ms": recent[0]["elapsed_ms"],
        "to_ms": recent[-1]["elapsed_ms"],
    }

    current_baseline = new_baseline
    return True, REASON_UPDATED, None


def get_baseline():
    """Returns the baseline in use (None if there is not one yet)."""

    return current_baseline
