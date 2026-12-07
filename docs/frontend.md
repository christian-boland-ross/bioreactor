# Frontend

The dashboard is a React and TypeScript application built with Vite. It displays sensor packets received over WebSocket. Setpoint controls currently simulate accepted or rejected responses locally; they do not send commands to the backend or MQTT gateway.

## Setup and development

Run these commands from `frontend/`:

```bash
npm ci
npm run dev
```

Open the URL printed by Vite, normally <http://localhost:5173>.

The dashboard connects to `ws://localhost:8000/ws` by default. Override this with the Vite environment variable `VITE_WEBSOCKET_URL`. The default server sends synthetic readings; the dashboard is not yet wired to MQTT.

To connect to a demo server on another computer on your local network, start the dashboard with that computer's IP address:

```bash
VITE_WEBSOCKET_URL=ws://<host-ip>:8000/ws ./run.sh
```

Replace `<host-ip>` with the server computer's local/hotspot IP address. The server must be listening on its network interfaces (`BIOREACTOR_HOST=0.0.0.0`) and allow inbound TCP port 8000. Start the dashboard from the repository root for this command.

## Commands

| Command | Description |
| --- | --- |
| `npm run dev` | Start the Vite development server |
| `npm run build` | Type-check and create a production bundle |
| `npm run lint` | Run ESLint |
| `npm run preview` | Preview the production bundle locally |

Run the frontend checks before submitting changes:

```bash
npm run lint
npm run build
```

The build output in `frontend/dist/` can be deployed to a static web host.

## WebSocket packet format

The dashboard expects one JSON sensor packet at a time:

```json
{
  "timestamp": "2026-11-23T14:30:00Z",
  "temperature": 36.8,
  "ph": 7.0,
  "stirringSpeed": 145
}
```

This browser-facing WebSocket schema is distinct from the MQTT sensor schema in the [protocol reference](MQTT_REFERENCE.md). A data adapter is still needed before the MQTT telemetry can feed this dashboard.
