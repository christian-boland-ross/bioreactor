# Bioreactor Data Analysis

Coursework for UCL's *ENGF0001: Engineering Challenges 26-27* course.

A full-stack bioreactor monitoring project. The React dashboard currently displays synthetic readings from a WebSocket demo server. MQTT ingestion and analysis are separate backend modules; setpoint submissions are simulated in the frontend.

## Quick start

Prerequisites: Node.js with npm, Python 3.10 or newer, and Bash. An MQTT broker is only needed to run the MQTT receiver.

From the repository root, start the dashboard and WebSocket demo:

```bash
./run.sh
```

Open <http://localhost:5173>. The launcher installs missing dependencies on first run; press **Ctrl+C** to stop both services.

## Documentation

- [Frontend guide](docs/frontend/README.md) — setup, development commands, WebSocket URL, and packet format.
- [Backend guide](docs/backend/README.md) — manual setup, WebSocket server, MQTT receiver, analysis, and tests.
- [MQTT guide](docs/mqtt/README.md) — broker configuration and mock publisher usage.
- [MQTT protocol reference](docs/MQTT_REFERENCE.md) — canonical topics, payloads, QoS, and sensor ranges.
- [TODO list](docs/TODO.md) — outstanding integration and broker-validation tasks.

## Repository structure

```text
.
├── backend/
│   ├── bioreactor/
│   │   ├── analysis/
│   │   ├── mqtt/
│   │   └── websocket/
│   ├── scripts/
│   └── tests/
├── docs/
│   ├── backend/README.md
│   ├── frontend/README.md
│   ├── mqtt/README.md
│   ├── MQTT_REFERENCE.md
│   └── TODO.md
├── frontend/
├── scripts/mqtt/mock.sh
└── run.sh
```
