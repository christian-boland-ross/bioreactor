"""Application entry point for the bioreactor backend."""

import asyncio

from data_analysis.mqtt import client as mqtt_client
from data_analysis.websocket import server as websocket_server


def main() -> None:
    """Start MQTT ingestion and the WebSocket server, then shut them down together."""

    mqtt_started = False

    try:
        mqtt_client.start()
        mqtt_started = True
    """Run the WebSocket server and its MQTT ingestion lifecycle."""
    try:
        asyncio.run(websocket_server.main())
    except KeyboardInterrupt:
        print("\nStopping backend...")
    finally:
        if mqtt_started:
            mqtt_client.stop()
            mqtt_client.print_summary()
        mqtt_client.print_summary()


if __name__ == "__main__":
    main()
