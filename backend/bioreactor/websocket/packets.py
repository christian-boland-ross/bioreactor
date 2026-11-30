import math
from datetime import datetime, timezone


def create_sensor_packet(sequence: int) -> dict[str, str | float | int]:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": round(37.0 + 0.3 * math.sin(sequence / 5), 2),
        "ph": round(7.0 + 0.05 * math.sin(sequence / 8), 2),
        "stirringSpeed": 150 + round(5 * math.sin(sequence / 6)),
    }
