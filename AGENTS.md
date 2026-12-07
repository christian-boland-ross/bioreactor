# Repository guidance

## Project layout

- `controller/` contains the actuator and sensor controller firmware.
- `networker/` contains the Wi-Fi/MQTT gateway firmware and scripts.
- `backend/` contains the Python MQTT receiver, analysis tools, and MQTT-to-WebSocket bridge.
- `frontend/` contains the React dashboard.
- Keep project documentation in `docs/`, using flat filenames such as `docs/backend.md`. The root `README.md` is the project entry point.

## Contracts and current boundaries

- Treat `docs/MQTT_REFERENCE.md` as the canonical MQTT and UART contract. Update it when topics, payloads, limits, or delivery behavior change.
- Controller-to-networker UART telemetry is CSV; networker MQTT telemetry is JSON.
- Dashboard WebSocket packets use a separate schema; the backend maps MQTT sensor readings to it.
- The receiver accepts `null` temperature/pH values and forwards them as unavailable readings.
- Do not conflate receiver warning ranges with controller command limits.

## Local configuration and credentials

- `networker/creds.h`, `networker/mosquitto.conf`, and `networker/mosquitto.passwd` are local setup files and must not be committed.
- Start from the tracked `networker/creds.example.h` and `networker/mosquitto.example.conf` templates. Create the password file once per broker setup; do not generate or overwrite it on every run.
- `run.sh` creates ignored `backend/.env` and `backend/mosquitto-demo.conf` files for a loopback-only mock-data demo when no live broker configuration exists. Do not overwrite existing local configuration files.
- Keep real Wi-Fi/MQTT credentials out of source, docs, logs, and examples. Update `.gitignore` if new local credential paths are added.

## Validation

Run commands from the repository root unless a guide says otherwise:

- `python3 controller/subsystems/test_subsystems.py`
- `python3 networker/test_networker.py`
- `make controller` and `make network` when Arduino CLI, the ESP32 core, and required libraries are available.
- `npm --prefix frontend run lint` and `npm --prefix frontend run build` for frontend changes.
- `cd backend && python3 -m unittest discover -s tests -v` for backend changes.

Do not upload firmware or actuate hardware unless explicitly requested. Physical calibration and wiring require separate verification.
