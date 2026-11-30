# Bioreactor Data Analysis

Coursework for UCL's *ENGF0001: Engineering Challenges 26-27* course.

A full-stack project for monitoring and analysing a bioreactor. The React dashboard displays temperature, pH, and stirring-speed data, while the Python backend receives MQTT readings, stores them locally, calculates basic statistics, and detects sensor anomalies.

> **Project status:** the frontend dashboard and backend MQTT/data-processing modules are implemented in separate parts. Setpoint submissions are currently simulated in the frontend, and no backend entry point is implemented in `backend/main.py` yet.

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
├── frontend/                 # React and TypeScript dashboard
│   ├── src/
│   │   ├── components/       # Charts, controls, layout, and sensor cards
│   │   ├── hooks/            # Sensor, setpoint, and connection state
│   │   ├── services/         # WebSocket/API/mock implementations
│   │   └── types/            # Shared TypeScript types
│   └── package.json
└── backend/                  # Python MQTT and data-analysis modules
    ├── config.py             # MQTT and storage configuration
    ├── mqtt_client.py        # MQTT receiving and in-memory storage
    ├── data_logger.py        # Persistent JSON storage
    ├── bioreactor_stats.py   # Basic statistics
    ├── anomaly_detection.py  # Sensor anomaly analysis
    ├── send_packets.py       # WebSocket packet sender example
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
- Paho MQTT
- python-dotenv

## Prerequisites

- Node.js (a recent LTS release is recommended)
- npm
- Python 3.10 or newer
- A Mosquitto or other MQTT broker

## Getting Started

Clone the repository and enter the project directory:

```bash
git clone https://github.com/FarhaAzeem/bioreactor_data_analysis.git
cd bioreactor_data_analysis
```

### Frontend

1. Install the frontend dependencies:

   ```bash
   cd frontend
   npm ci
   ```

   Use `npm install` instead if you need to update the dependency lockfile.

2. Start the Vite development server:

   ```bash
   npm run dev
   ```

3. Open the URL printed by Vite, normally <http://localhost:5173>.

The dashboard currently reads live packets from `ws://localhost:8000/ws`. Setpoint changes are processed locally with simulated accepted/rejected responses rather than sent to a real backend.

### Backend

1. Create a Python environment and install dependencies:

   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create `backend/.env` and configure the MQTT connection:

   ```dotenv
   MQTT_BROKER=your-broker-address
   MQTT_PORT=1883
   MQTT_USERNAME=
   MQTT_PASSWORD=
   MQTT_CLIENT_ID=
   MQTT_TOPIC=bioreactor/sensors/#

   MAX_RECORDS_PER_SENSOR=10000
   LOG_FILE_PATH=data/sensor_log.json
   LOG_FLUSH_EVERY=10
   ```

   `MQTT_BROKER` is required. MQTT credentials and the client ID are optional.

3. Start the MQTT receiver:

   ```bash
   python mqtt_client.py
   ```

   The receiver connects in the background, subscribes to the configured topic, keeps the latest readings in memory, and writes batched readings to `LOG_FILE_PATH`.

4. Run the analysis modules:

   ```bash
   python anomaly_detection.py
   ```

   `anomaly_detection.py` flushes pending records and checks the saved JSON history. `bioreactor_stats.py` provides a Python module with basic statistics; it does not have a command-line entry point.

## MQTT Data Format

Incoming MQTT messages must be JSON objects containing a supported sensor type, numeric value, and timestamp:

```json
{
  "type": "temp",
  "value": 37.2,
  "timestamp": "2026-11-23T14:30:00Z"
}
```

Supported sensor types are:

| MQTT type | Meaning |
| --- | --- |
| `temp` | Temperature |
| `ph` | pH |
| `rpm` | Stirring speed |
| `elapsed_time` | Elapsed process time |

The sensor names accepted for statistics and anomaly detection are `temp`, `ph`, and `rpm`.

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
| `python mqtt_client.py` | Receive and log MQTT sensor readings |
| `python anomaly_detection.py` | Analyse saved readings and print detected anomalies |
