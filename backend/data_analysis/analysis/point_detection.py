# Finds point anomalies: single readings that do not fit the baseline.
#
# Two tests are used on every row:
#
#   1. Modified z-score (one variable at a time)
#        score = 0.6745 x (value - median) / MAD
#      The median and MAD are used instead of the mean and standard deviation
#      because outliers hardly change them. A score above 3.5 (or below -3.5)
#      is the usual rule of thumb for an outlier.
#
#   2. Mahalanobis distance (all variables together)
#        D squared = (x - means) x inverse covariance x (x - means)
#      This catches an unusual COMBINATION of values that are each normal on
#      their own. For normal data D squared follows a chi-square distribution
#      with 3 degrees of freedom, so a value above 16.27 is the top 0.1 %.
#
# This file does not collect data or build the baseline. It is given rows and a
# baseline (see baseline.py). A row can be reported by both tests.
#
# Each anomaly is a dictionary:
#     {"index": position in rows, "elapsed_ms": ..., "sensor": "temp" / "ph" /
#      "rpm" / "all", "method": ..., "score": ...}

SENSORS = ["temp", "ph", "rpm"]

MODIFIED_Z_LIMIT = 3.5
MAHALANOBIS_LIMIT = 16.27    # chi-square, 3 degrees of freedom, 99.9 %


def modified_z_score(value, median, mad):
    return 0.6745 * (value - median) / mad


def mahalanobis_squared(values, means, inverse_covariance):
    """Squared Mahalanobis distance of one row (values in the order temp, ph, rpm)."""

    differences = [value - mean for value, mean in zip(values, means)]

    total = 0.0
    for i in range(len(differences)):
        for j in range(len(differences)):
            total += differences[i] * inverse_covariance[i][j] * differences[j]

    return total


def find_point_anomalies(rows, baseline):
    """Returns a list of anomalies found in the rows, oldest first."""

    anomalies = []

    for index, row in enumerate(rows):
        # Test 1: each variable on its own
        for sensor in SENSORS:
            stats = baseline["variables"][sensor]
            score = modified_z_score(row[sensor], stats["median"], stats["mad"])

            if abs(score) > MODIFIED_Z_LIMIT:
                anomalies.append({
                    "index": index,
                    "elapsed_ms": row["elapsed_ms"],
                    "sensor": sensor,
                    "method": "modified z-score",
                    "score": score,
                })

        # Test 2: all variables together
        values = [row[sensor] for sensor in SENSORS]
        distance = mahalanobis_squared(values, baseline["means"], baseline["inverse_covariance"])

        if distance > MAHALANOBIS_LIMIT:
            anomalies.append({
                "index": index,
                "elapsed_ms": row["elapsed_ms"],
                "sensor": "all",
                "method": "mahalanobis",
                "score": distance,
            })

    return anomalies
