# Backend

The Python backend contains an MQTT receiver, a WebSocket bridge for the dashboard, local sensor logging, and analysis tools. The dashboard server starts the MQTT receiver and forwards live and mock sensor packets to connected browsers.

## Setup

The default `./run.sh` demo needs the Mosquitto broker and client tools (`mosquitto` and `mosquitto_pub`). On Ubuntu/Debian, install them with:

```bash
sudo apt update
sudo apt install mosquitto mosquitto-clients
```

The package may start a system broker on port 1883. The local demo starts its own broker on the same port, so stop the system service first if it is running:

```bash
sudo systemctl stop mosquitto
```

Only stop that service when using the local demo. If it is the broker you want to use, configure its address and credentials in `backend/.env`; `run.sh` then leaves it running and does not start the local demo broker.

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
| `python -m bioreactor.websocket.server` | Bridge MQTT sensor packets to the dashboard over WebSocket |
| `python -m bioreactor.mqtt.client` | Receive and log MQTT sensor readings |
| `python -m bioreactor.analysis.anomaly_detection` | Analyse saved readings and print detected anomalies |
| `python -m unittest discover -s tests -v` | Run backend tests |

Running the WebSocket server directly requires a valid `MQTT_BROKER` setting; only `./run.sh` bootstraps the local demo configuration.

The WebSocket server listens at `ws://127.0.0.1:8000/ws` by default. When `backend/.env` is absent, `./run.sh` creates an ignored local demo configuration and starts Mosquitto plus the mock sensor publisher. This requires Mosquitto and `mosquitto_pub` to be installed; it does not require Wi-Fi or hardware.

For live gateway telemetry, create or edit `backend/.env` with the broker settings below before running `./run.sh`. The launcher then uses the configured broker and does not start its local demo. To switch the generated demo config to live MQTT, replace `MQTT_BROKER=127.0.0.1` with the broker address and remove `BIOREACTOR_LOCAL_DEMO=1`. If the configured broker is unavailable, the MQTT client retries and the dashboard waits for live data.

The local demo broker listens only on `127.0.0.1` and allows anonymous connections; do not expose this demo configuration to a network. The physical gateway needs separate Wi-Fi and broker settings in `networker/creds.h`; see the [networker guide](networker.md).

The bridge maps `temp` to `temperature`, `ph` to `ph`, and `rpm` to `stirringSpeed`. Since the gateway's `elapsed_ms` is uptime rather than wall-clock time, the WebSocket `timestamp` is the backend's UTC receive time. Unavailable temperature or pH readings remain `null`; the dashboard shows them as unavailable and leaves gaps in their charts.

To let another device on your local network connect, set `BIOREACTOR_HOST=0.0.0.0` before starting the server (or `./run.sh`). This listens on all network interfaces; only do this on a trusted network, and allow inbound TCP port 8000 in the host's firewall if needed. The WebSocket endpoint has no authentication.

For example, to host the dashboard on a friend's computer, they can run:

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

Keep credentials local; do not commit them. See the [MQTT guide](mqtt.md) for running the mock publisher and the [protocol reference](MQTT_REFERENCE.md) for the message contract. The receiver accepts `null` temperature or pH readings, forwards them as unavailable values, and omits those missing measurements from its numeric log.

The legacy sender in `backend/scripts/legacy_send_packets.py` targets a separate WebSocket endpoint and is not part of the dashboard connection.
