from datetime import datetime, timezone
from typing import Literal, TypedDict


GatewayStatus = Literal["online", "offline", "unknown"]


class DashboardSensorPacket(TypedDict):
    timestamp: str
    temperature: float | None
    ph: float | None
    stirringSpeed: int


class DashboardGatewayStatusPacket(TypedDict):
    type: Literal["gateway_status"]
    status: GatewayStatus


DashboardMessage = DashboardSensorPacket | DashboardGatewayStatusPacket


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


def create_gateway_status_packet(status: GatewayStatus) -> DashboardGatewayStatusPacket:
    return {"type": "gateway_status", "status": status}
