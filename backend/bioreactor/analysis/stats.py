# Calculates statistics on the sensor readings that have arrived.


from bioreactor.mqtt import client as mqtt_client


def get_values(sensor_type):
    """Returns just the numbers for one sensor, e.g. [37.1, 37.2, 37.2, ...]."""

    readings = mqtt_client.get_readings(sensor_type) # read the most recent readings from each sensor (oldest first)

    values = []
    for reading in readings:
        values.append(reading["value"])

    return values


def calculate_basic_statistics(sensor_type):
    """PLACEHOLDER: a simple example showing how to use the data.

    Replace or extend this once the real statistics are decided.
    Returns None if no readings have arrived for this sensor yet.
    """

    values = get_values(sensor_type)

    if len(values) == 0:
        return None

    return {
        "count": len(values),
        "latest": values[-1],
        "minimum": min(values),
        "maximum": max(values),
        "mean": sum(values) / len(values),
    }


def calculate_all_statistics():
    """Runs the statistics for every sensor. Returns {sensor_type: results}."""

    results = {}

    for sensor_type in mqtt_client.SENSOR_TYPES:
        results[sensor_type] = calculate_basic_statistics(sensor_type)

    return results
