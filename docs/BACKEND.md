# Backend

The Python backend contains a WebSocket demo server, an MQTT receiver with local logging, and sensor analysis tools.

## Setup

Run these commands from `backend/`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Commands

Run these from `backend/`:

| Command | Description |
| --- | --- |
| `python -m bioreactor.websocket.server` | Serve synthetic sensor packets over WebSocket |
| `python -m bioreactor.mqtt.client` | Receive and log MQTT sensor readings |
| `python -m bioreactor.analysis.anomaly_detection` | Analyse saved readings and print detected anomalies |
| `python -m unittest discover -s tests -v` | Run backend tests |

The WebSocket server listens at `ws://127.0.0.1:8000/ws` and sends a sample packet once per second. It does not connect to MQTT. The dashboard reconnects automatically if the WebSocket server is temporarily unavailable.

## MQTT configuration

The MQTT receiver requires broker settings in `backend/.env`, for example:

```dotenv
MQTT_BROKER=your-broker-address
MQTT_PORT=1883
MQTT_USERNAME=your-username
MQTT_PASSWORD=your-password
MQTT_CLIENT_ID=unique-client-id
```

Keep credentials local; do not commit them. See the [MQTT guide](../mqtt/README.md) for running the mock publisher and the [protocol reference](../MQTT_REFERENCE.md) for the message contract.

The legacy sender in `backend/scripts/legacy_send_packets.py` targets a separate WebSocket endpoint and is not part of the dashboard connection.
