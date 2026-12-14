# Repository guidance

## Project layout

- `controller/` contains the actuator and sensor controller firmware.
- `networker/` contains the Wi-Fi/MQTT gateway firmware and scripts.
- `backend/` contains the Python MQTT receiver, analysis tools, and MQTT-to-WebSocket bridge.
- `frontend/` contains the React dashboard.
- Keep one short guide per system in `docs/`: controller, networker, MQTT broker, backend and frontend. The root `README.md` is the entry point. Put pin connections first in hardware guides, grouped by subsystem: pin, destination, brief purpose. Keep wiring lists free of implementation details; place setup and detailed checks below in collapsible sections. Do not use tables or separate deep-dive guides.

## Contracts and current boundaries

- Treat `docs/mqtt.md` as the canonical MQTT and UART contract. Update it when topics, payloads, limits, or delivery behavior change.
- Controller-to-networker UART telemetry is CSV; networker MQTT telemetry is JSON.
- Dashboard WebSocket packets use a separate schema; the backend maps MQTT sensor readings to it.
- The receiver accepts `null` temperature/pH values and forwards them as unavailable readings.
- Receiver warning ranges are diagnostic only and retain out-of-range readings; they are not controller command limits or safe operating limits.
- The dashboard reports WebSocket connectivity and sensor-data freshness separately. Gateway status currently remains `unknown` because the backend subscribes only to sensor messages; actuator-state telemetry is not forwarded. Sensor data is stale after five seconds without a packet.
- Dashboard setpoint controls are frontend simulations; do not describe them as live actuator controls.

## Firmware layout constraints

- `controller/` and `networker/` are Arduino sketch directories. Keep each `.ino` at its sketch root unless the Makefile/build commands are updated with the move.
- `controller/controller.ino` explicitly includes the subsystem `.cpp` files because Arduino CLI does not compile that subfolder automatically. Update those includes if firmware source files move.
- Shell and Windows MQTT tools are platform-specific entry points over shared local configuration; do not remove one platform's scripts as duplicates of the other.

## Local configuration and credentials

- `networker/creds.h`, `networker/mosquitto.conf`, and `networker/mosquitto.passwd` are local setup files and must not be committed.
- Start from the tracked `networker/creds.example.h` and `networker/mosquitto.example.conf` templates. Create the password file once per broker setup; do not generate or overwrite it on every run.
- `run.sh` uses an ignored `backend/.env` for mock-data demo mode when no live broker configuration exists. If it must start Mosquitto, that broker uses built-in local-only mode; if a broker is already listening on localhost, the launcher reuses it without changing its binding or authentication. Do not overwrite existing local configuration files.
- Keep real Wi-Fi/MQTT credentials out of source, docs, logs, and examples. Update `.gitignore` if new local credential paths are added.

## Validation

Run commands from the repository root unless a guide says otherwise:

- `python3 controller/subsystems/test_subsystems.py`
- `python3 networker/test_networker.py`
- `make controller` and `make network` when Arduino CLI, the ESP32 core, and required libraries are available.
- `npm --prefix frontend run lint` and `npm --prefix frontend run build` for frontend changes.
- `cd backend && python3 -m unittest discover -s tests -v` for backend changes.

Do not upload firmware or actuate hardware unless explicitly requested. Physical calibration and wiring require separate verification.
