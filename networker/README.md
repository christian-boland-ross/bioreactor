# Networker: setup and usage

The networker is an **Espressif ESP32-DevKitC** that connects the Arduino Nano ESP32 controller to the project's Mosquitto MQTT broker. It receives readings over UART, publishes them over Wi-Fi, and passes validated MQTT commands back to the controller.

This guide covers getting it running. [How it works](HOW_IT_WORKS.md) explains the firmware and message flow. The controller and broker interfaces follow the existing [MQTT and UART reference](../docs/MQTT_REFERENCE.md).

**Board difference:** the older root documentation describes two Nano ESP32 boards. This directory now uses a DevKitC as the networker, with the GPIO wiring below. The controller remains a Nano ESP32. Always supply the DevKitC board override in the build commands below; the root Makefile still defaults to the Nano.

## What you need

- An ESP32-DevKitC networker, the Nano ESP32 controller, USB data cables, and three jumper wires.
- A trusted 2.4 GHz Wi-Fi network or hotspot shared by the networker and broker computer. Client isolation must be disabled so devices can reach each other.
- Arduino CLI with Espressif's `esp32:esp32` core and the PubSubClient library.
- Mosquitto and its client tools on the broker computer. On Debian/Ubuntu, install `mosquitto` and `mosquitto-clients`.
- Python 3 and `g++` if you want to run the software checks.

Run the commands in this guide **from the repository root**, the directory containing `controller/`, `networker/`, and `backend/`.

## 1. Connect the two boards

Disconnect power while wiring. Cross transmit to receive and connect the grounds:

| Nano ESP32 controller | ESP32-DevKitC networker |
| --- | --- |
| D1 / TX | GPIO26 / IO26, receive |
| D0 / RX | GPIO27 / IO27, transmit |
| GND | GND |

The link uses **115200 baud, 8 data bits, no parity, and 1 stop bit**, with 3.3 V logic. The controller uses `Serial1`; the networker uses `Serial2`. Power each board through its own USB connection for this setup; the jumper wires only connect TX, RX, and ground.

On the DevKitC, use the headers marked **IO26 and IO27**, not the headers marked RX/TX or D0/D1. The RX/TX headers belong to its USB serial interface, while D0/D1 are flash pins. GPIO26/27 also avoid the GPIO16/17 restrictions on WROVER modules. See [Espressif's DevKitC pin guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html) when identifying the headers.

## 2. Set the networker's connection details

Create the ignored local credentials file once. This command preserves an existing file:

```sh
test -e networker/creds.h || cp networker/creds.example.h networker/creds.h
```

Edit `networker/creds.h` locally:

| Setting | What to enter |
| --- | --- |
| `WIFI_SSID` | Wi-Fi or hotspot name |
| `WIFI_PASSWORD` | Wi-Fi password |
| `MQTT_HOST` | Broker computer's Wi-Fi/LAN IPv4 address |
| `MQTT_USER` | Account configured on the broker |
| `MQTT_PASSWORD` | Password for that MQTT account |

The firmware connects on port 1883, configured in `config.h`. Do not use `localhost` or `127.0.0.1` for `MQTT_HOST`: from the ESP32, those addresses refer to the ESP32 itself. Keep real connection details out of commits and shared screenshots.

## 3. Make the project broker reachable

If the project broker is already running and accepting LAN connections, reuse its address and account. Do not create another broker or replace its password file. The existing [broker connection guide](../docs/connecting.md) describes the shared-host setup.

The bundled watcher and mock scripts also read the host and port from `networker/mosquitto.conf`. Create that local configuration without overwriting an existing one, even when using an existing broker:

```sh
test -e networker/mosquitto.conf || cp networker/mosquitto.example.conf networker/mosquitto.conf
```

The template listens only on loopback. Edit its listener to use the broker computer's actual LAN IP; for example, if that IP is `192.168.1.50`:

```conf
listener 1883 192.168.1.50
allow_anonymous false
password_file networker/mosquitto.passwd
```

Set `MQTT_HOST` to the same IP. If you are connecting to an existing broker, the scripts use this listener line as their destination; you do not need to start another broker or create a local password file. Continue to the build step.

If you are hosting a new broker on this computer, create the password file **only if it does not already exist**:

```sh
test -e networker/mosquitto.passwd || mosquitto_passwd -c networker/mosquitto.passwd bioreactor
```

The prompt sets the password for the `bioreactor` account; use the same account and password in `creds.h`. To add or update an account in an existing password file, use `mosquitto_passwd` without `-c`, which would replace the file.

Start the configured broker and leave the terminal open:

```sh
./networker/scripts/broker.sh
```

Allow inbound TCP 1883 in the host firewall if needed. If the port is already in use, check whether the existing broker is the one you should use. The default local demo started by `./run.sh` is loopback-only when it starts its own broker, so it cannot serve the physical ESP32. MQTT on this listener has no TLS; use the shared trusted network.

## 4. Build and upload the networker

With the ESP32 core installed, install PubSubClient if it is missing:

```sh
arduino-cli lib install PubSubClient
```

For this classic ESP32-DevKitC, use Arduino's **ESP32 Dev Module** target, `esp32:esp32:esp32`. Compile with:

```sh
make network FQBN=esp32:esp32:esp32
```

Find the DevKitC's port with `arduino-cli board list`. When you are ready to flash that board, replace the example port with its actual port:

```sh
make upload FQBN=esp32:esp32:esp32 PORT=/dev/ttyUSB0
```

On Windows the port is usually named something like `COM5`. In Arduino IDE, open `networker/networker.ino`, select **ESP32 Dev Module**, install PubSubClient, and select the DevKitC's port. The controller firmware and its Nano board selection stay as they are.

## 5. Watch the system

With both boards running and the broker available, open a second terminal:

```sh
./networker/scripts/watch.sh
```

This subscribes to `bioreactor/#` using the local broker configuration and credentials. Expect retained gateway status followed by sensor and actuator messages, normally once per second:

```text
bioreactor/status online
bioreactor/sensors/data {"temp":30.10,"ph":7.02,"rpm":500,"elapsed_ms":1234}
bioreactor/actuators/state {"heater_on":0,"motor_pwm":310,"base_on":0,"acid_on":0,"elapsed_ms":1234}
```

`online` only confirms the gateway's broker connection. Fresh sensor messages are the useful check that controller telemetry is arriving. A sensor fault can legitimately appear as `null` for temperature or pH.

For USB diagnostic messages, use:

```sh
make monitor PORT=/dev/ttyUSB0
```

The firmware does not print every reading to USB; use the MQTT watcher to see telemetry. If the broker computer's IP changes, update its listener and `MQTT_HOST`, restart the broker, and rebuild/re-upload the networker.

## Software checks and mock mode

Run the host checks without hardware or real credentials:

```sh
python3 networker/test_networker.py
```

To check the broker and watcher with synthetic messages, run `./networker/scripts/mock.sh` in another terminal. It publishes mock readings and mock commands about every 500 ms. These use separate mock topics; the gateway logs mock commands and does not forward them to the controller. This verifies the software/broker path, not the physical UART wiring.

Native PowerShell equivalents are `networker/scripts/windows/broker.ps1`, `watch.ps1`, and `mock.ps1`. They use the same local configuration files. The host-side `set-broker-ip.ps1` helper updates the listener and `MQTT_HOST` together when the broker laptop's IP changes.

## If something is missing

| Symptom | What to check |
| --- | --- |
| Build cannot find `creds.h` | Create it from the example, then fill in your settings. |
| MQTT keeps retrying | Wi-Fi credentials, broker IP, listener binding, account/password, firewall, and hotspot client isolation. |
| Status is online but no live telemetry | Crossed UART wires, shared ground, correct GPIO26/27 headers, and running controller firmware. |
| Mock data works but live data does not | Mock messages bypass the boards; check power, UART wiring, and the gateway connection. |
| A command is rejected | Check its format and limits in the protocol reference. Never retain actuator commands. |

Live MQTT commands can operate the controller's actuators. The [protocol reference](../docs/MQTT_REFERENCE.md) documents them; dashboard setpoint controls currently remain frontend simulations. Physical wiring, calibration, and the complete hardware path need in-person verification.
