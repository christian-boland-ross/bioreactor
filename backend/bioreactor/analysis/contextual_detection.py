# Finds contextual anomalies: readings that look normal on their own but do not
# fit the other variables measured at the same moment.
#
# Method: regression residuals
#   The baseline holds a regression for each variable that predicts it from the
#   other two, e.g. ph = intercept + a x temp + b x rpm. For each reading:
#       residual = actual value - predicted value
#       score    = residual / residual SD (the normal spread of the residuals)
#   A score above 3.5 (or below -3.5) means the value is far from what the other
#   variables say it should be.
#
# Example: if pH normally falls as temperature rises, a pH that stays high while
# the temperature rises is odd even though both values are inside their normal ranges.
#
# This file does not collect data or build the baseline. It is given rows and a
# baseline (see baseline.py). Each anomaly is a dictionary:
#     {"index": position in rows, "elapsed_ms": ..., "sensor": "temp" / "ph" / "rpm",
#      "method": "regression residual", "score": ...}
#
# A variable that is unrelated to the others (a regression that explains little) is
# simply checked against its own normal spread, so this test then agrees with the
# modified z-score in point_detection.py. When one variable is far off, the
# regressions of the other variables that use it can be flagged too.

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
