# Bioreactor

Coursework for UCL's *ENGF0001: Engineering Challenges 26-27*. The project combines a two-board bioreactor controller, an MQTT gateway, a Python backend, and a React dashboard.

## Quick start

Install Node.js 20.19+ or 22.12+, Python 3.10+, and Bash. The default local demo also requires Mosquitto and `mosquitto_pub`; on Ubuntu/Debian, install them with:

```bash
sudo apt update
sudo apt install mosquitto mosquitto-clients
```

The package may start its own broker service on port 1883. The local demo also uses that port, so if the service is active, stop it before running the demo:

```bash
sudo systemctl stop mosquitto
```

If you already have a broker you intend to use, leave it running and configure `backend/.env` with its address and optional credentials. `run.sh` will use it instead of starting the local demo. The [backend guide](docs/backend.md) has more details.

Run from the repository root:

```bash
./run.sh
```

Without a live broker configuration, `run.sh` creates ignored local configuration, starts a loopback-only broker, and publishes mock readings. Open <http://localhost:5173>. Press **Ctrl+C** to stop the services.

## Hardware firmware

The two Arduino Nano ESP32 boards communicate over 115200-baud, 3.3 V UART:

- **Controller** reads sensors and drives the actuators.
- **Networker** connects to Wi-Fi/Mosquitto, publishes telemetry, and forwards validated commands to the controller.

From the repository root, use `make controller` or `make network` to compile the corresponding firmware. Firmware builds require `arduino-cli`, the ESP32 board core, and (for the networker) PubSubClient. See the [controller guide](docs/controller.md) and [networker guide](docs/networker.md) for wiring, setup, and tests.

## Documentation

- [Backend](docs/backend.md) — MQTT-to-WebSocket bridge, receiver, and analysis tools.
- [Frontend](docs/frontend.md) — dashboard development and WebSocket contract.
- [MQTT setup](docs/mqtt.md) — broker, receiver, and mock publisher.
- [Networker setup](docs/networker.md) — gateway firmware and scripts.
- [Connecting to the broker](docs/connecting.md) — shared-hotspot client instructions.
- [Controller](docs/controller.md) — hardware, UART commands, and subsystem checks.
- [MQTT and UART protocol reference](docs/MQTT_REFERENCE.md) — canonical topics, payloads, and delivery behavior.
- [Known gaps and next steps](docs/TODO.md).

## Repository layout

```text
backend/       Python MQTT receiver, analysis, and WebSocket bridge
controller/    Controller board firmware
docs/          Project guides and protocol references
frontend/      React dashboard
networker/     MQTT gateway firmware and scripts
scripts/       Repository-level development utilities
run.sh         Start the dashboard and MQTT-to-WebSocket bridge
```
