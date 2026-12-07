# Contributor quickstart

This guide is for making changes. For running the demo, start with the root [README](../README.md); for component details, use the guides linked there.

## Before every work session

Start by checking whether you have uncommitted work:

```sh
git status --short --branch
```

Save any work before switching branches. Do not discard changes just to update your branch.

For a new task, update your local `main` from the remote every time you begin, then create a task branch:

```sh
git switch main
git pull --ff-only origin main
git switch -c feature/short-description
```

Use a descriptive branch name such as `fix/mqtt-reconnect` or `docs/update-setup`. If continuing an existing task branch, still update `main` at the start of the session, then merge it into your task branch:

```sh
git switch main
git pull --ff-only origin main
git switch feature/short-description
git merge main
```

If Git reports conflicts or the fast-forward pull fails, stop and ask for help rather than forcing the update or resetting the branch.

## Work and submit changes

`main` is protected. Do not commit or push work directly to it. Commit changes on your task branch, push that branch, and open a pull request targeting `main`:

```sh
git status --short
git diff --check
git add path/to/your-changed-file
git commit -m "Describe the change"
git push -u origin feature/short-description
```

Stage only the files you intend to include; avoid blindly staging the whole repository. In the pull request, summarize the behavior changed, list the checks you ran, and mention anything that still needs hardware verification. Wait for review and merge through the pull request.

## Project map and boundaries

The sensor-data path is:

```text
controller --CSV over UART--> networker --JSON over MQTT--> backend --WebSocket--> frontend
```

- `controller/` reads sensors and drives actuators.
- `networker/` bridges the controller UART to Wi-Fi/MQTT.
- `backend/` subscribes to MQTT sensor messages, logs readings, and forwards them to the dashboard.
- `frontend/` renders WebSocket readings. Its setpoint controls currently simulate responses; they do not command the gateway.

The local `./run.sh` demo uses synthetic readings and a localhost broker. It is useful for software development, but it does not verify the physical gateway, sensor calibration, or actuator behavior. The backend's receiver warning ranges are diagnostic only; they are not controller limits or verified safe operating limits.

Treat [MQTT_REFERENCE.md](MQTT_REFERENCE.md) as the canonical topic and payload contract. Update it and the relevant component guide when changing a contract. Keep real credentials and local files such as `backend/.env`, `networker/creds.h`, `networker/mosquitto.conf`, and `networker/mosquitto.passwd` out of commits.

## Setup and checks

The root `./run.sh` creates the Python environment and installs app dependencies when needed; it does not install system packages. It requires Python 3.10+, Node.js 20.19+ or 22.12+, Bash, and Mosquitto with `mosquitto_pub` for the demo. See the [backend guide](backend.md) for live broker configuration.

Run the host-side checks from the repository root:

```sh
python3 controller/subsystems/test_subsystems.py
python3 networker/test_networker.py
```

Run backend tests after installing its requirements:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

Run frontend checks after installing its dependencies:

```sh
npm --prefix frontend ci
npm --prefix frontend run lint
npm --prefix frontend run build
```

Firmware compilation is optional for software-only changes and requires Arduino CLI, the `esp32:esp32:nano_nora` core, and PubSubClient for the networker:

```sh
make controller
make network
```

Builds and host-side tests do not replace in-person verification of wiring, calibration, or actuator behavior. Do not upload firmware or actuate hardware unless explicitly requested.
