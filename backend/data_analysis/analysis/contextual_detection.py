# Detects readings inconsistent with other sensors using regression residuals.

SENSORS = ["temp", "ph", "rpm"]

RESIDUAL_LIMIT = 3.5


def predict(regression, row):
    """The value the regression expects for this row, from the other variables."""

    predicted = regression["intercept"]

    for sensor, coefficient in regression["coefficients"].items():
        predicted += coefficient * row[sensor]

    return predicted


def find_contextual_anomalies(rows, baseline):
    """Returns a list of anomalies found in the rows, oldest first."""

    anomalies = []

    for index, row in enumerate(rows):
        for sensor in SENSORS:
            regression = baseline["regressions"][sensor]

            residual = row[sensor] - predict(regression, row)
            score = residual / regression["residual_sd"]

            if abs(score) > RESIDUAL_LIMIT:
                anomalies.append({
                    "index": index,
                    "elapsed_ms": row["elapsed_ms"],
                    "sensor": sensor,
                    "method": "regression residual",
                    "score": score,
                })

    return anomalies
