# Backend

The Python backend contains a synthetic WebSocket demo server, an MQTT receiver with local logging, and sensor analysis tools. The MQTT receiver is not currently connected to the dashboard's WebSocket server.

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

The WebSocket server listens at `ws://127.0.0.1:8000/ws` by default and sends a synthetic sample packet once per second. It does not connect to MQTT. The dashboard reconnects automatically if the WebSocket server is temporarily unavailable.

To let another device on your local network connect, set `BIOREACTOR_HOST=0.0.0.0` before starting the server (or `./run.sh`). This listens on all network interfaces; only do this on a trusted network, and allow inbound TCP port 8000 in the host's firewall if needed. The WebSocket endpoint has no authentication.

For example, to host the demo on a friend's computer, they can run:

```bash
BIOREACTOR_HOST=0.0.0.0 ./run.sh
```

Then connect the dashboard on another computer by setting `VITE_WEBSOCKET_URL` to `ws://<host-ip>:8000/ws` when starting it. See the [frontend guide](frontend.md) for the client command.

## MQTT configuration

The MQTT receiver requires broker settings in `backend/.env`, for example:

```dotenv
MQTT_BROKER=your-broker-address
MQTT_PORT=1883
MQTT_USERNAME=your-username
MQTT_PASSWORD=your-password
MQTT_CLIENT_ID=unique-client-id
```

Keep credentials local; do not commit them. See the [MQTT guide](mqtt.md) for running the mock publisher and the [protocol reference](MQTT_REFERENCE.md) for the message contract. The gateway may send `null` for unavailable temperature or pH; the current receiver rejects `null` sensor values, as noted in the [known gaps](TODO.md).

The legacy sender in `backend/scripts/legacy_send_packets.py` targets a separate WebSocket endpoint and is not part of the dashboard connection.
