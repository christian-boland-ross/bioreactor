import asyncio
import json
import os

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

from bioreactor.websocket.packets import create_sensor_packet

HOST = os.environ.get("BIOREACTOR_HOST", "127.0.0.1")
PORT = 8000
SEND_INTERVAL_SECONDS = 1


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