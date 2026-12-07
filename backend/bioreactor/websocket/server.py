import asyncio
import json
import os

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

from bioreactor.mqtt import client as mqtt_client
from bioreactor.mqtt.client import SensorCallback, SensorValues
from bioreactor.websocket.packets import (
    DashboardSensorPacket,
    create_dashboard_packet,
)

HOST = os.environ.get("BIOREACTOR_HOST", "127.0.0.1")
PORT = 8000
dashboard_clients: set[ServerConnection] = set()


async def handle_connection(websocket: ServerConnection) -> None:
    if websocket.request.path != "/ws":
        await websocket.close(code=1008, reason="Expected WebSocket path /ws")
        return

    dashboard_clients.add(websocket)
    print("Dashboard connected")
    try:
        await websocket.wait_closed()
    finally:
        dashboard_clients.discard(websocket)
        print("Dashboard disconnected")


async def broadcast_packet(packet: DashboardSensorPacket) -> None:
    message = json.dumps(packet)
    for websocket in tuple(dashboard_clients):
        try:
            await websocket.send(message)
        except ConnectionClosed:
            dashboard_clients.discard(websocket)


def create_sensor_callback(
    loop: asyncio.AbstractEventLoop,
) -> SensorCallback:
    def schedule_broadcast(packet: DashboardSensorPacket) -> None:
        asyncio.create_task(broadcast_packet(packet))

    def on_sensor_reading(values: SensorValues, _: int) -> None:
        packet = create_dashboard_packet(
            values["temp"],
            values["ph"],
            values["rpm"],
        )
        loop.call_soon_threadsafe(schedule_broadcast, packet)

    return on_sensor_reading


async def main() -> None:
    loop = asyncio.get_running_loop()
    on_sensor_reading = create_sensor_callback(loop)

    async with serve(handle_connection, HOST, PORT):
        print(f"WebSocket server listening at ws://{HOST}:{PORT}/ws")
        mqtt_client.start(on_sensor_reading)
        try:
            await asyncio.Future()
        finally:
            mqtt_client.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nWebSocket server stopped")