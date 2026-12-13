# Bioreactor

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

The dashboard controls are simulations. Remaining work: connect them to backend/MQTT commands with identifiable replies and pending/accepted/rejected/unconfirmed states, agree user-facing limits, and verify firmware builds, calibration and the complete hardware path, including missing data, disconnects and rejected commands.
