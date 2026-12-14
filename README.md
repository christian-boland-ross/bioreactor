# Bioreactor Monitoring and Analysis System

**Coursework archive** for UCL's *ENGF0001: Engineering Challenges 26-27* course.

This repository contains the completed coursework implementation of a controller, MQTT gateway, Python backend and React dashboard. It is retained as a reproducible software and documentation archive. The setpoint controls in the dashboard are simulations; live actuator commands remain subject to the safety checks and limits documented in the system guides.

The controller reads sensors and runs the heater, stirrer and pumps. The networker sends readings over Wi-Fi to an MQTT broker. The backend passes them to the dashboard.

```text
Controller → Networker → MQTT broker → Backend → Dashboard
```

## Try the dashboard without hardware

Install Python 3.10+, Node.js 20.19+ or 22.12+, Bash, Mosquitto and its client tools. On Ubuntu/Debian, the MQTT packages are `mosquitto mosquitto-clients`.

From the repository root:

```sh
./run.sh
```

Open <http://localhost:5173>. Press Ctrl+C to stop.

Without live broker settings, this starts a local demo publisher that generates synthetic readings; these do not come from the hardware. See the [MQTT guide](docs/mqtt.md) for the mock topic and the [backend guide](docs/backend.md) for how demo and live broker settings are selected. If an existing local broker needs a password, configure it using the backend guide below.

## System guides

- [Controller](docs/controller.md): sensor and actuator wiring, firmware and use.
- [Networker](docs/networker.md): connect the boards and get the gateway online.
- [MQTT broker](docs/mqtt.md): host or join the shared broker, topics and commands.
- [Backend](docs/backend.md): connect MQTT readings to the dashboard.
- [Frontend](docs/frontend.md): run and use the dashboard.

Commands in these guides run from the repository root unless stated otherwise. Keep passwords in local configuration files, never in commits.

## Archive status

The coursework is complete. The repository includes software demos and checks for the controller, networker, MQTT bridge, backend analysis and dashboard.

- Sensor values with a missing temperature or pH are handled as unavailable readings.
- WebSocket connectivity and sensor freshness are reported separately; gateway status currently remains `unknown` because the backend does not subscribe to gateway status messages.
- Statistical analysis and baseline limits are diagnostic; they are not safe operating limits.
- Physical wiring, actuator calibration and the complete hardware path require separate verification.
- The frontend setpoint controls are not connected to live actuators.
- Firmware upload and actuator operation should only be performed by someone authorised to do so with appropriate supervision and physical safeguards.
