# Bioreactor

Coursework for UCL's *ENGF0001: Engineering Challenges 26-27*. The project combines a two-board bioreactor controller, an MQTT gateway, a Python backend, and a React dashboard.

## Quick start

To run the current dashboard demo and its synthetic WebSocket server, install Node.js 20.19+ or 22.12+, Python 3.10+, and Bash, then run from the repository root:

```bash
./run.sh
```

Open <http://localhost:5173>. Press **Ctrl+C** to stop both services.

This quick start does **not** start the MQTT broker or connect MQTT data to the dashboard. The MQTT receiver and the browser demo currently run separately; see the documentation for their setup and known integration gaps.

## Hardware firmware

The two Arduino Nano ESP32 boards communicate over 115200-baud, 3.3 V UART:

- **Controller** reads sensors and drives the actuators.
- **Networker** connects to Wi-Fi/Mosquitto, publishes telemetry, and forwards validated commands to the controller.

From the repository root, use `make controller` or `make network` to compile the corresponding firmware. Firmware builds require `arduino-cli`, the ESP32 board core, and (for the networker) PubSubClient. See the [controller guide](docs/controller.md) and [networker guide](docs/networker.md) for wiring, setup, and tests.

## Documentation

- [Backend](docs/backend.md) — WebSocket demo, MQTT receiver, and analysis tools.
- [Frontend](docs/frontend.md) — dashboard development and WebSocket contract.
- [MQTT setup](docs/mqtt.md) — broker, receiver, and mock publisher.
- [Networker setup](docs/networker.md) — gateway firmware and scripts.
- [Connecting to the broker](docs/connecting.md) — shared-hotspot client instructions.
- [Controller](docs/controller.md) — hardware, UART commands, and subsystem checks.
- [MQTT and UART protocol reference](docs/MQTT_REFERENCE.md) — canonical topics, payloads, and delivery behavior.
- [Known gaps and next steps](docs/TODO.md).

## Repository layout

```text
backend/       Python MQTT receiver, analysis, and WebSocket demo
controller/    Controller board firmware
docs/          Project guides and protocol references
frontend/      React dashboard
networker/     MQTT gateway firmware and scripts
scripts/       Repository-level development utilities
run.sh         Start the dashboard and WebSocket demo
```
