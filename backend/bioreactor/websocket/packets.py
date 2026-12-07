from datetime import datetime, timezone
from typing import TypedDict


class DashboardSensorPacket(TypedDict):
    timestamp: str
    temperature: float | None
    ph: float | None
    stirringSpeed: int


def create_dashboard_packet(
    temperature: float | None,
    ph: float | None,
    stirring_speed: int,
) -> DashboardSensorPacket:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": temperature,
        "ph": ph,
        "stirringSpeed": stirring_speed,
    }
