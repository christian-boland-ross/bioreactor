# MQTT

The MQTT receiver follows the [MQTT protocol reference](MQTT_REFERENCE.md). Live and mock readings use the four-field sensor JSON payload; status uses plain-text `online` or `offline`.

## Configure the receiver

When no live broker configuration is present, `./run.sh` creates or reuses its ignored local-demo configuration, starts Mosquitto in built-in local-only mode if no broker is listening on localhost, and starts the mock sensor publisher. A generated `backend/.env` keeps the demo mode on subsequent runs. If a broker is already listening, the launcher reuses it without changing its binding or authentication. The newly started demo broker is intended for dashboard development and is not reachable by the physical gateway.

For live telemetry, set the broker values in `backend/.env`:

```dotenv
MQTT_BROKER=your-broker-address
MQTT_PORT=1883
MQTT_USERNAME=your-username
MQTT_PASSWORD=your-password
MQTT_CLIENT_ID=unique-client-id
```

Then run the receiver from `backend/`:

```bash
python -m bioreactor.mqtt.client
```

Sensor values outside the receiver's diagnostic ranges—temperature 18–30 °C, pH 3.0–7.5, RPM 500–1500—are retained and logged with a warning. They are not controller setpoint limits: firmware accepts temperature 25–35 °C, pH 6–8, and RPM 250–1000 (or 0 to stop). The WebSocket server forwards readings, not gateway status or actuator-state telemetry. See the [protocol reference](MQTT_REFERENCE.md) for the canonical distinction.

## Publish mock readings

The mock publisher requires the Mosquitto client tools (`mosquitto_pub`). It publishes mock JSON readings to the reference mock topic every second. Temperature, pH, and RPM start at randomized values and drift within bounded ranges, so the demo looks more like changing sensor readings. `elapsed_ms` increases by 1000 each sample to match that interval. Run it from the repository root:

```bash
export MQTT_BROKER=your-broker-address
export MQTT_PORT=1883
export MQTT_USERNAME=your-username
export MQTT_PASSWORD=your-password
./scripts/mqtt/mock.sh
```

The script reads connection settings from the shell environment, not from `backend/.env`. Set `MQTT_BROKER` explicitly; the script exits with an error if it is unset.
