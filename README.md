# Bioreactor Data Analysis

Coursework for UCL's *ENGF0001: Engineering Challenges 26-27* course.

A full-stack project for monitoring and analysing a bioreactor. The React dashboard displays temperature, pH, and stirring-speed data, while the Python backend receives MQTT readings, stores them locally, calculates basic statistics, and detects sensor anomalies.

> **Project status:** the dashboard connects to a WebSocket demo server that streams synthetic sensor packets. MQTT ingestion and analysis are separate backend modules. Setpoint submissions are still simulated in the frontend.

## Table of Contents

- [Features](#features)
- [Repository Structure](#repository-structure)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Getting Started](#getting-started)
- [Frontend](#frontend)
- [Backend](#backend)
- [Data Formats](#data-formats)
- [Available Commands](#available-commands)

## Features

### Dashboard

- Live temperature, pH, and stirring-speed readings
- Historical line charts for the latest 50 sensor packets
- Setpoint controls for temperature, pH, and stirring speed
- Pending, accepted, and rejected setpoint feedback
- Connection status indicator
- Responsive dashboard layout

### Backend

- MQTT connection with automatic reconnection
- JSON payload validation and supported sensor filtering
- In-memory storage capped at a configurable number of records
- Thread-safe JSON log storage with batched writes
- Basic sensor statistics
- Contextual, flatline, drift, unstable-reading, and level-shift anomaly detection

## Repository Structure

```text
.
├── run.sh                    # Start the dashboard and WebSocket demo
├── frontend/                 # React and TypeScript dashboard
│   ├── src/
│   │   ├── components/       # Charts, controls, layout, and sensor cards
│   │   ├── hooks/            # Sensor, setpoint, and connection state
│   │   ├── services/         # WebSocket/API/mock implementations
│   │   └── types/            # Shared TypeScript types
│   └── package.json
├── docs/
│   └── MQTT_REFERENCE.md
├── scripts/
│   └── mqtt/
│       └── mock.sh
└── backend/                  # Python backend
    ├── bioreactor/
    │   ├── analysis/         # Statistics and anomaly detection
    │   ├── mqtt/             # MQTT client, settings, and data logger
    │   └── websocket/        # Dashboard server and packet format
    ├── scripts/
    │   └── legacy_send_packets.py
    ├── tests/
    │   └── test_websocket_packets.py
    └── requirements.txt
```

## Tech Stack

**Frontend**

- React 19
- TypeScript
- Vite
- Tailwind CSS
- Recharts
- ESLint

**Backend**

- Python 3
- websockets
- Paho MQTT
- python-dotenv

## Prerequisites

- Node.js (a recent LTS release is recommended)
- npm
- Bash
- Python 3.10 or newer
- A Mosquitto or other MQTT broker

## Getting Started

Clone the repository and enter the project directory:

```bash
git clone https://github.com/FarhaAzeem/bioreactor_data_analysis.git
cd bioreactor_data_analysis
```

Run the frontend and WebSocket backend together from the repository root:

```bash
./run.sh
```

On first run, the script creates `backend/.venv` and installs the Python dependencies if needed, and runs `npm ci` if the frontend dependencies are missing. It then starts both services. Open <http://localhost:5173>; stop them together with **Ctrl+C**.

### Frontend

To run only the frontend manually, install its dependencies:

```bash
cd frontend
npm ci
```

Use `npm install` instead if you need to update the dependency lockfile.

Then start the Vite development server:

```bash
npm run dev
```

Open the URL printed by Vite, normally <http://localhost:5173>.

The dashboard reads packets from `ws://localhost:8000/ws` by default. You can override this with the Vite environment variable `VITE_WEBSOCKET_URL`. Setpoint changes are processed locally with simulated accepted/rejected responses rather than sent to the backend.

### Backend

To run only the backend manually, create a Python environment and install dependencies:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Then start the WebSocket server:

```bash
python -m bioreactor.websocket.server
```

The server listens at `ws://127.0.0.1:8000/ws` and sends one sample sensor packet per second using the agreed format. These are demonstration readings; this WebSocket-only server does not connect to MQTT. The dashboard reconnects automatically if the WebSocket server is temporarily unavailable.

Run the MQTT receiver or anomaly analysis from `backend/` with `python -m bioreactor.mqtt.client` or `python -m bioreactor.analysis.anomaly_detection`. These MQTT modules require `MQTT_BROKER` to be set in `backend/.env`. The legacy sender under `backend/scripts/` targets a separate WebSocket endpoint; it is not part of the dashboard connection.

## MQTT Data Format

The receiver follows [the MQTT reference](./docs/MQTT_REFERENCE.md). Live and mock sensor messages are plain-text CSV with exactly four fields:

```text
temp,ph,rpm,elapsed_ms
25.40,6.80,1200,1000
```

| Field | Type | Meaning |
| --- | --- | --- |
| `temp` | Decimal | Temperature in degrees Celsius |
| `ph` | Decimal | pH |
| `rpm` | Integer | Motor speed in revolutions per minute |
| `elapsed_ms` | Integer | Gateway elapsed time in milliseconds, not wall-clock time |

The receiver uses these topics:

| Purpose | Topic | QoS | Retained |
| --- | --- | --- | --- |
| Live sensor data | `bioreactor/sensors/data` | 0 | No |
| Gateway status | `bioreactor/status` | 1 subscription; publisher-defined | Yes |
| Mock sensor data | `bioreactor/mock/esp32-to-broker/sensors/data` | 1 | No |

Status payloads are plain-text `online` or `offline`. Sensor values outside the documented ranges are retained and logged with a validation warning rather than discarded.

Set `MQTT_BROKER` in `backend/.env` to the broker address. For example:

```dotenv
MQTT_BROKER=your-broker-address
MQTT_PORT=1883
MQTT_USERNAME=your-username
MQTT_PASSWORD=your-password
MQTT_CLIENT_ID=unique-client-id
```

The topic settings (`MQTT_SENSOR_TOPIC`, `MQTT_STATUS_TOPIC`, `MQTT_MOCK_TOPIC`) default to the reference topics above and can be overridden in the same file.

To publish mock readings (requires `mosquitto_pub`), run from the project root:

```bash
export MQTT_USERNAME=your-username
export MQTT_PASSWORD=your-password
./scripts/mqtt/mock.sh
```

The script defaults to the broker host in the reference; set `MQTT_BROKER` or `MQTT_PORT` in the environment to override it.

## Frontend Packet Format

The dashboard WebSocket handler expects one JSON sensor packet at a time:

```json
{
  "timestamp": "2026-11-23T14:30:00Z",
  "temperature": 36.8,
  "ph": 7.0,
  "stirringSpeed": 145
}
```

## Available Commands

### Frontend

Run these from the `frontend/` directory:

| Command | Description |
| --- | --- |
| `npm run dev` | Start the Vite development server |
| `npm run build` | Build the TypeScript project and create a production bundle |
| `npm run lint` | Run ESLint across the project |
| `npm run preview` | Preview the production bundle locally |

Create and preview the production bundle:

```bash
npm run build
npm run preview
```

Run the frontend checks before submitting or deploying changes:

```bash
npm run lint
npm run build
```

The contents of `frontend/dist/` can be deployed to a static web host.

### Backend

Run these from the `backend/` directory:

| Command | Description |
| --- | --- |
| `python -m bioreactor.websocket.server` | Serve demo sensor packets to the dashboard over WebSocket |
| `python -m bioreactor.mqtt.client` | Receive and log MQTT sensor readings |
| `python -m bioreactor.analysis.anomaly_detection` | Analyse saved readings and print detected anomalies |
| `python -m unittest discover -s tests -v` | Run backend tests |
