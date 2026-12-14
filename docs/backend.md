# Backend

The Python backend receives MQTT readings, saves sensor logs, forwards readings to the dashboard over WebSocket and analyses recent sensor history.

Live anomaly detections are temporarily recorded in `backend/data/test_anomaly_log.json`, once per anomaly event for each backend run. Entries include the anomaly type and affected sensor readings; this test log is generated locally and ignored by Git.

## Run it

For the whole dashboard with mock data, run `./run.sh` from the repository root. It installs dependencies and uses an ignored `backend/.env` for demo settings when no live configuration exists.

For real readings, create or edit `backend/.env` with the shared broker details:

```dotenv
MQTT_BROKER=your-broker-ip
MQTT_PORT=1883
MQTT_USERNAME=your-username
MQTT_PASSWORD=your-password
MQTT_CLIENT_ID=unique-name-for-this-backend
```

Remove `BIOREACTOR_LOCAL_DEMO=1` if present, then run `./run.sh`. Keep credentials out of Git. The [MQTT guide](mqtt.md) covers the broker setup.

The demo starts a local-only broker if needed, or reuses one already on localhost without changing its settings. It also starts the synthetic publisher described in the [MQTT guide](mqtt.md), which sends mock readings once per second. In demo mode, `run.sh` points the backend's sensor subscription at the same mock topic. If that broker requires authentication, use its credentials in `.env` and remove the demo flag; this selects the configured broker without starting mock data.

To run only the backend, from `backend/`:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m data_analysis.websocket.server
```

Configure `.env` first; starting the server directly does not set up a demo broker. Its default address is `ws://127.0.0.1:8000/ws`. If MQTT is unavailable it retries, but cannot deliver new readings.

## Connect another computer

On the backend computer, run from the repository root:

```sh
BIOREACTOR_HOST=0.0.0.0 ./run.sh
```

Allow TCP 8000 through its firewall if needed. Set the dashboard's server address using the [frontend guide](frontend.md). This endpoint has no authentication; only expose it on a trusted network.

## What reaches the dashboard

- MQTT `temp`, `ph` and `rpm` become `temperature`, `ph` and `stirringSpeed`.
- `timestamp` is the backend's UTC receive time, not the gateway's uptime.
- Missing temperature/pH stays `null` and is omitted from numeric logs.
- The backend subscribes only to its configured sensor topic. In local demo mode, `run.sh` sets that topic to the mock publisher's topic; it does not subscribe to gateway status or actuator-state topics.
- Out-of-range sensor readings are kept with a diagnostic warning; those warnings are not command or safe operating limits.

The WebSocket also sends versioned `baseline` and `analysis` packets. Each backend session trains from its own live readings once it has at least 50 suitable synchronized samples; until then, it uses the checked-in no-fault dataset at `backend/data/baseline_log.json`. Saved sensor history from earlier sessions is not used for detection. Incomplete, physically implausible and point-anomalous samples are excluded. The baseline packet reports whether training succeeded and, if not, why it was held. Analysis runs about once a second over readings currently held in memory and reports the number of synchronized samples, the analysis window, anomaly events and event counts by method. It detects point anomalies (modified z-score and Mahalanobis distance), contextual anomalies (regression residuals) and collective shifts (EWMA). Baseline limits are diagnostic thresholds only, not safe operating limits. The dashboard displays baseline training progress, per-sensor statistics, event counts once detection is active, and recent anomaly details.

From `backend/`, use `python -m data_analysis.mqtt.client` to receive and log without the dashboard, or `python -m data_analysis.analysis.stats_main` to analyse saved readings.

Check backend changes from `backend/`: `python -m unittest discover -s tests -v`.
