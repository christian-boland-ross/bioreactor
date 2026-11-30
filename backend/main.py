import asyncio
import json
import math
from datetime import datetime, timezone

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

HOST = "127.0.0.1"
PORT = 8000
SEND_INTERVAL_SECONDS = 1


def create_sensor_packet(sequence: int) -> dict[str, str | float | int]:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": round(37.0 + 0.3 * math.sin(sequence / 5), 2),
        "ph": round(7.0 + 0.05 * math.sin(sequence / 8), 2),
        "stirringSpeed": 150 + round(5 * math.sin(sequence / 6)),
    }


async def handle_connection(websocket: ServerConnection) -> None:
    if websocket.request.path != "/ws":
        await websocket.close(code=1008, reason="Expected WebSocket path /ws")
        return

    print("Dashboard connected")
    sequence = 0

    try:
        while True:
            packet = create_sensor_packet(sequence)
            await websocket.send(json.dumps(packet))
            sequence += 1
            await asyncio.sleep(SEND_INTERVAL_SECONDS)
    except ConnectionClosed:
        print("Dashboard disconnected")


async def main() -> None:
    async with serve(handle_connection, HOST, PORT):
        print(f"WebSocket server listening at ws://{HOST}:{PORT}/ws")
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nWebSocket server stopped")