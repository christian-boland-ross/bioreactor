# Frontend

The React dashboard displays temperature, pH and stirring speed received from the backend. Its setpoint controls simulate responses locally; they do not operate hardware.

## Run it

For the whole local demo, run `./run.sh` from the repository root and open <http://localhost:5173>.

To work on just the frontend:

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

It connects to `ws://localhost:8000/ws`, so the backend must be running for readings to arrive.

To use a backend on another computer, replace the example address with its LAN IP:

```sh
VITE_WEBSOCKET_URL=ws://192.168.1.50:8000/ws npm --prefix frontend run dev
```

The backend must allow network connections; see the [backend guide](backend.md).

## Read the dashboard

- WebSocket connection: whether your browser is connected to the backend.
- Gateway status: currently reported as `unknown`; the backend does not subscribe to gateway status messages. It does not confirm controller or actuator health.
- Data freshness: readings become stale after five seconds without a sensor packet. Last readings stay visible.
- `--` and gaps in charts: a sensor reading is unavailable.

The backend sends sensor JSON like `{"timestamp":"2026-12-09T12:00:00Z","temperature":30.1,"ph":7.02,"stirringSpeed":500}`. Temperature and pH may be `null`. A gateway status packet may be sent as `{"type":"gateway_status","status":"unknown"}`; online/offline gateway status is not currently received by the backend.

The Data analysis panel shows whether a statistical baseline exists, whether it was updated, the training window and retained-reading fraction, and mean/median/spread and statistical limits for each sensor. Baseline training uses current-session live samples and falls back to the checked-in no-fault dataset until at least 50 suitable synchronized samples are available; saved sensor history from earlier sessions is not used. The baseline is retrained about once a minute. While it is not ready, the panel shows how many complete samples are available and explains that anomaly detection has not started; zero events in this state does not mean the readings were checked and found normal. Limits are anomaly thresholds, not safe operating limits. Once a baseline exists, the panel summarizes point, contextual and collective anomalies and lists recent events with their detection method, sensor, score and elapsed-time range where available. Analysis event times are gateway elapsed time, not the UTC timestamps used by the live sensor charts.

Check frontend changes:

```sh
npm --prefix frontend run lint
npm --prefix frontend run build
```
