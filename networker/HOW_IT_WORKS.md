# How the networker works

The networker is the bridge between the controller's wired serial interface and the project's Wi-Fi MQTT network. The Arduino Nano ESP32 controller handles sensors and actuators. The ESP32-DevKitC networker handles connectivity, checks messages, and translates their format.

For wiring, credentials, and build commands, start with [setup and usage](README.md). The existing [MQTT and UART reference](../docs/MQTT_REFERENCE.md) defines the message contract; its older two-Nano wiring description is superseded for this DevKitC networker by the wiring in this directory's README.

## The path through the system

```text
Nano ESP32 controller                 ESP32-DevKitC networker
  sensors and actuators  <-- UART -->  Wi-Fi/MQTT gateway
                                              |
                                         Wi-Fi / TCP
                                              |
                                       Mosquitto broker
                                              |
                                       Python backend
                                              |
                                      dashboard WebSocket
```

The networker connects to the broker as an MQTT client. It does not run the broker or talk directly to the dashboard. The backend subscribes to sensor messages and maps them into the dashboard's separate WebSocket format.

The UART connection works in both directions. Readings travel from the controller to the networker, while accepted commands travel back to the controller. On the networker, `Serial2` receives on GPIO26 and transmits on GPIO27 at 115200 baud, 8N1. Its USB `Serial` connection is reserved for diagnostics.

## Turning controller readings into MQTT messages

The controller sends a newline-terminated CSV line once per second. It contains seven fields in a fixed order:

```text
temperature,ph,rpm,heater_on,motor_pwm,base_on,acid_on
30.10,7.02,500,0,310,0,0
```

The field names above are an explanation, not a header sent by the controller. The gateway collects bytes until a newline, ignores carriage returns, and discards oversized lines or lines containing non-printable characters. A line may arrive across several loop iterations; it does not need to arrive all at once.

The protocol code then requires exactly seven values. It checks that RPM is a nonnegative integer no greater than 65535, actuator flags are 0 or 1, motor PWM is an integer from 0 to 1023, and the acid/base flags are not both on. Temperature and pH can be finite numbers or `nan`, which the controller uses for unavailable readings. These telemetry checks are separate from command limits and are not safe operating limits.

A valid line becomes two JSON objects:

| MQTT topic | Contents |
| --- | --- |
| `bioreactor/sensors/data` | `temp`, `ph`, `rpm`, `elapsed_ms` |
| `bioreactor/actuators/state` | `heater_on`, `motor_pwm`, `base_on`, `acid_on`, `elapsed_ms` |

Temperature and pH `nan` values become JSON `null`, so the backend can show an unavailable reading. Actuator fields describe commanded output states; they do not prove that a heater, motor, or pump physically worked.

`elapsed_ms` is time since the networker started, not the controller's time or a clock timestamp. It resets on restart and wraps after about 49.7 days. Both objects from a reading receive the same value.

Telemetry is published at QoS 0 and is not retained. There is no history buffer: samples read while MQTT is disconnected are dropped. The sensor and actuator messages are separate publications, so receiving one does not guarantee receipt of the other. If the sensor publish fails, the current code skips the actuator publish for that reading.

## Passing commands back to the controller

The gateway subscribes to `bioreactor/commands/#`. For the named setpoint topics, a numeric payload is expanded into the controller's text command:

| MQTT topic | Example payload | UART line | Accepted values |
| --- | --- | --- | --- |
| `bioreactor/commands/setpoint/temp` | `30` | `temp 30` | 25–35 °C |
| `bioreactor/commands/setpoint/ph` | `7.2` | `ph 7.2` | pH 6–8 |
| `bioreactor/commands/setpoint/rpm` | `500` | `rpm 500` | Integer 250–1000, or 0 to stop stirring |
| `bioreactor/commands/control/stop` | `stop` | `stop` | Stops all actuators |

Each UART command ends with a newline. Full text commands, such as `temp 30`, are also accepted under the live command subtree. Payloads must be printable text, nonempty, and shorter than 40 bytes; the expanded command must also fit. Embedded newlines, binary data, non-finite numbers, and unsupported commands are rejected before transmission.

The controller checks commands again before applying them. Its `# ok` or `# rejected` UART reply is translated to `controller: ok` or `controller: rejected` on `bioreactor/controller/result`. Gateway-side failures use `gateway: rejected` or `gateway: UART busy`. These plain-text results use QoS 0, are not retained, and contain no request ID. Send one command at a time if you need to associate a reply with a request; a missing reply leaves the outcome unconfirmed.

Commands must be published **without retention**. Retained commands can be delivered again after the gateway reconnects, and the current client callback does not filter retained deliveries. A network command is also not a substitute for a physical emergency stop: a broken connection can prevent it reaching the controller.

## Connections, status, and mock messages

At startup the firmware begins UART, joins the configured Wi-Fi network, and attempts MQTT authentication. The broker host and account come from the private `creds.h`; topics, pins, and timings come from `config.h`.

Wi-Fi automatic reconnection is enabled. While Wi-Fi is connected, failed MQTT connections are retried at five-second intervals. The MQTT keepalive is 60 seconds and its socket timeout is one second. UART is serviced on every update, though synchronous connection attempts can still delay an iteration.

After connecting and subscribing, the gateway publishes retained `online` on `bioreactor/status`, retrying that publication once per second until it succeeds. It registers retained `offline` as its last will, which Mosquitto publishes when it detects an unexpected disconnect. Detection is not immediate. Neither status value establishes controller health or proves fresh sensor data is arriving.

The gateway also subscribes to `bioreactor/mock/broker-to-esp32/commands/#`. It only logs those mock command topics over USB and never forwards them to UART. The mock scripts separately publish synthetic sensor JSON to `bioreactor/mock/esp32-to-broker/sensors/data`; the networker does not turn that mock sensor topic into live controller telemetry.

The dashboard tracks its WebSocket connection, gateway status, and sensor freshness separately. It marks readings stale after five seconds without a sensor packet. Actuator-state telemetry is not currently forwarded to it, and its setpoint controls are frontend simulations.

## Where the code lives

| File | Responsibility |
| --- | --- |
| `networker.ino` | Calls `Gateway::begin()` from setup and `Gateway::update()` from loop. |
| `gateway.cpp` / `gateway.h` | Owns UART, Wi-Fi, MQTT, reconnects, and routing. |
| `protocol.cpp` / `protocol.h` | Validates commands and converts CSV into JSON, without hardware I/O. |
| `config.h` | UART GPIOs, baud rate, topics, and connection timings. |
| `creds.example.h` | Template for the ignored local `creds.h`. |
| `scripts/` | Broker launcher, MQTT watcher, and mock publishers for shell and Windows. |
| `test_networker.py` | Compiles the gateway/protocol with fake I/O and checks routing, framing, validation, and reconnect behavior. |

The sketch and `.cpp` files stay together because Arduino builds that layout directly. The host checks exercise the software bridge, while an ESP32 firmware build checks the real board APIs. Neither check verifies physical wiring, Wi-Fi reception, broker reachability from the board, or sensor calibration.
