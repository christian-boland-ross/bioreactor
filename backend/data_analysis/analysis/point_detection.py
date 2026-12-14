# Detects point anomalies using modified z-scores and Mahalanobis distance.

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
