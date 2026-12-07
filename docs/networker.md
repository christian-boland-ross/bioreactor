# Networker — Arduino Nano ESP32

`networker/networker.ino` is the entry point. It initializes modules and calls their updates. Firmware sources stay in `networker/`, and Arduino compiles the `.cpp` files normally. Build with `arduino-cli` and the `esp32:esp32:nano_nora` board core; the networker also requires the PubSubClient library.

| Files | Responsibility |
| --- | --- |
| `networker.ino` | Setup and loop calls |
| `gateway.h/.cpp` | Wi-Fi/MQTT, controller UART, message routing and reconnects |
| `protocol.h/.cpp` | Command validation and JSON telemetry formatting; no IO |
| `config.h` | Topics, UART pins and connection timing |
| `creds.h` / `creds.example.h` | Local connection settings and tracked template |

The gateway uses direct calls internally; there are no transport wrappers or custom callback interfaces. Protocol parsing stays separate so it can be checked without hardware. Controller CSV UART framing and MQTT JSON payloads are unchanged, with each value under its own key.

From the repository root, copy `networker/creds.example.h` to `networker/creds.h` and `networker/mosquitto.example.conf` to `networker/mosquitto.conf` once per local setup. Fill in local Wi-Fi and broker settings. Create `networker/mosquitto.passwd` once per broker setup with `mosquitto_passwd`; these files are local-only and ignored by Git.

This network-facing broker setup is separate from the loopback-only broker that `./run.sh` starts when no local broker exists; the physical networker cannot connect to that broker. If `./run.sh` reuses an existing broker, its existing network binding applies.

From the repository root:

```sh
make network
make upload PORT=/dev/ttyACM0
python3 networker/test_networker.py
```

The tests compile the modules separately and exercise the full bridge with fake IO. See the [MQTT and UART protocol reference](MQTT_REFERENCE.md) for wiring, commands, payloads and hardware verification limits. Wi-Fi/MQTT credentials live in the local `networker/creds.h`; the MQTT scripts read credentials from that file.

Native Windows scripts live in `networker/scripts/windows/`, including `set-broker-ip.ps1`. They read the same `networker/creds.h` and `networker/mosquitto.conf` as the shell scripts. Retained online status is retried once per second while UART processing continues. See the [broker connection guide](connecting.md) for the shared-hotspot workflow.
