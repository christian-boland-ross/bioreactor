import asyncio
import json

from websockets.asyncio.server import ServerConnection, broadcast, serve

from data_analysis.analysis import anomaly_log, stats_main
from data_analysis.websocket import packets

HOST = "127.0.0.1"
PORT = 8000
ANALYSIS_INTERVAL_SECONDS = 1
BASELINE_INTERVAL_SECONDS = 60

clients = set()

# Shown to a dashboard that connects before the first baseline attempt
last_baseline_packet = packets.baseline_packet(False, "none", None)


def send_to_all(packet):
    # allow_nan=False makes a stray NaN raise an error instead of sending invalid JSON
    broadcast(clients, json.dumps(packet, allow_nan=False))


# ---------- Work done in a thread (reads the log file, so it can block) ----------
def make_baseline_packet():
    updated, reason, sensor = stats_main.update_baseline()
    return packets.baseline_packet(updated, reason, sensor)


def make_analysis_packet():
    rows = stats_main.get_memory_rows()
    anomalies = stats_main.check_rows(rows)
    anomaly_log.log_anomalies(anomalies, rows)
    return packets.analysis_packet(rows, anomalies)


# ---------- Background tasks ----------
async def baseline_loop():
    global last_baseline_packet
    while True:
        try:
            last_baseline_packet = await asyncio.to_thread(make_baseline_packet)
            send_to_all(last_baseline_packet)
        except Exception as error:
            print(f"Baseline update failed: {error}")
        await asyncio.sleep(BASELINE_INTERVAL_SECONDS)


async def analysis_loop():
    while True:
        try:
            send_to_all(await asyncio.to_thread(make_analysis_packet))
        except Exception as error:
            print(f"Analysis failed: {error}")
        await asyncio.sleep(ANALYSIS_INTERVAL_SECONDS)


# ---------- Connections ----------
async def handle_connection(websocket: ServerConnection) -> None:
    if websocket.request.path != "/ws":
        await websocket.close(code=1008, reason="Expected WebSocket path /ws")
        return

    print("Dashboard connected")
    clients.add(websocket)

    try:
        # A dashboard that connects late still gets the latest baseline
        await websocket.send(json.dumps(last_baseline_packet, allow_nan=False))
        await websocket.wait_closed()
    finally:
        clients.discard(websocket)
        print("Dashboard disconnected")


async def main() -> None:
    async with serve(handle_connection, HOST, PORT):
        print(f"WebSocket server listening at ws://{HOST}:{PORT}/ws")
        await asyncio.gather(baseline_loop(), analysis_loop())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nWebSocket server stopped")