import asyncio
import json

from websockets.asyncio.server import ServerConnection, broadcast, serve

from data_analysis.analysis import anomaly_log, stats_main
from data_analysis.mqtt import client as mqtt_client
from data_analysis.websocket import packets

HOST = "127.0.0.1"
PORT = 8000
ANALYSIS_INTERVAL_SECONDS = 1
BASELINE_INTERVAL_SECONDS = 60

clients = set()
current_gateway_status = "unknown"

# Shown to a dashboard that connects before the first baseline attempt
last_baseline_packet = packets.baseline_packet(False, "none", None)


def send_to_all(packet):
    # allow_nan=False makes a stray NaN raise an error instead of sending invalid JSON
    broadcast(clients, json.dumps(packet, allow_nan=False))


def create_sensor_callback(loop):
    def on_sensor_reading(values, _elapsed_ms):
        packet = packets.create_dashboard_packet(
            values["temp"],
            values["ph"],
            values["rpm"],
        )
        loop.call_soon_threadsafe(send_to_all, packet)

    return on_sensor_reading


def create_gateway_status_callback(loop):
    def on_gateway_status(status):
        def broadcast_status():
            global current_gateway_status
            if status == current_gateway_status:
                return

            current_gateway_status = status
            send_to_all(packets.create_gateway_status_packet(status))

        loop.call_soon_threadsafe(broadcast_status)

    return on_gateway_status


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
        await websocket.send(json.dumps(
            packets.create_gateway_status_packet(current_gateway_status)
        ))
        # A dashboard that connects late still gets the latest baseline
        await websocket.send(json.dumps(
            last_baseline_packet,
            allow_nan=False,
        ))
        await websocket.wait_closed()
    finally:
        clients.discard(websocket)
        print("Dashboard disconnected")


async def main() -> None:
    loop = asyncio.get_running_loop()
    callbacks = mqtt_client.MqttCallbacks(
        sensor_reading=create_sensor_callback(loop),
        gateway_status=create_gateway_status_callback(loop),
    )
    mqtt_started = False

    try:
        async with serve(handle_connection, HOST, PORT):
            print(f"WebSocket server listening at ws://{HOST}:{PORT}/ws")
            mqtt_client.start(callbacks)
            mqtt_started = True
            await asyncio.gather(baseline_loop(), analysis_loop())
    finally:
        if mqtt_started:
            mqtt_client.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nWebSocket server stopped")