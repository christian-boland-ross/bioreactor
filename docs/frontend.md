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
- Gateway status: whether the networker is connected to MQTT. It does not confirm controller or actuator health. `unknown` means status is unavailable.
- Data freshness: readings become stale after five seconds without a sensor packet. Last readings stay visible.
- `--` and gaps in charts: a sensor reading is unavailable.

The backend sends sensor JSON like `{"timestamp":"2026-12-09T12:00:00Z","temperature":30.1,"ph":7.02,"stirringSpeed":500}`. Temperature and pH may be `null`. Status arrives separately as `{"type":"gateway_status","status":"online"}`; status can also be `offline` or `unknown`.

Check frontend changes:

```sh
npm --prefix frontend run lint
npm --prefix frontend run build
```
