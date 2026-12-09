# Networker pins — ESP32-DevKitC

Disconnect power before wiring. Signals are 3.3 V. Arrows mean “connect to”.

- **IO26 / GPIO26** → controller **D1 / TX** — receives readings.
- **IO27 / GPIO27** → controller **D0 / RX** — sends commands.
- **GND** → controller **GND** — shared ground.
- **USB** → its own USB power source — powers the networker.

Use the headers labelled **IO26/IO27**, not RX/TX or D0/D1. Do not join the boards' power rails. The UART link uses 115200 baud.

The networker passes controller readings to Wi-Fi/MQTT and sends commands back. Controller USB is not its command interface.

<details>
<summary>Wi-Fi, firmware setup and checks</summary>

## Set it up

1. Join the same trusted 2.4 GHz Wi-Fi/hotspot as the broker computer. Devices must be allowed to talk to each other.
2. Copy `networker/creds.example.h` to `networker/creds.h` if it does not already exist.
3. Fill in `WIFI_SSID`, `WIFI_PASSWORD`, `MQTT_HOST`, `MQTT_USER` and `MQTT_PASSWORD` locally. Use the broker computer's LAN IP, not localhost.
4. Follow the [MQTT guide](mqtt.md) to start or connect to the broker. Do not commit local credentials.

Install Arduino CLI, the `esp32:esp32` core and PubSubClient. Compile for the DevKitC:

```sh
arduino-cli lib install PubSubClient
make network FQBN=esp32:esp32:esp32
```

Find the networker port with `arduino-cli board list`. To upload, use its actual port:

```sh
make upload FQBN=esp32:esp32:esp32 PORT=/dev/ttyUSB0
```

Keep the `FQBN` override: the Makefile otherwise defaults to the controller's Nano board. Windows ports look like `COM5`.

## Check it works

```sh
./networker/scripts/watch.sh
```

Expect `bioreactor/status online`, then sensor and actuator messages about once per second. Online means the gateway reached MQTT; fresh sensor messages show controller data is arriving.

- No MQTT connection: check Wi-Fi, broker IP, password, firewall port 1883 and hotspot client isolation.
- Online but no readings: check board power, crossed UART wires and shared ground.
- Broker IP changed: update `MQTT_HOST` and the broker listener, restart the broker and rebuild/upload the networker.

USB diagnostics: `make monitor PORT=/dev/ttyUSB0`. Software check: `python3 networker/test_networker.py`.

</details>
