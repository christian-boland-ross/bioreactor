"""Application entry point for the bioreactor backend."""

import asyncio

from data_analysis.mqtt import client as mqtt_client
from data_analysis.websocket import server as websocket_server


def main() -> None:
    """Run the WebSocket server and its MQTT ingestion lifecycle."""
    try:
        asyncio.run(websocket_server.main())
    except KeyboardInterrupt:
        print("\nStopping backend...")
    finally:
        mqtt_client.print_summary()


if __name__ == "__main__":
    main()
