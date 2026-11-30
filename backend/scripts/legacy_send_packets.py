"""Legacy sender for a separate WebSocket endpoint; not used by the dashboard."""

import asyncio
import json
from websockets.asyncio.client import connect

async def main():
    uri = "ws://192.168.1.50:8765/ws/packets"

    async with connect(uri) as ws:
        packet = {
            "id": 1,
            "data": {"temperature": 23.5}
        }

        await ws.send(json.dumps(packet))
        print("Packet sent")

asyncio.run(main())