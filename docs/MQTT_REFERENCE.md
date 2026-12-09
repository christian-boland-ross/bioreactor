# MQTT Reference

Sensor and actuator telemetry published to MQTT is JSON: each measurement is a named key-value pair in a JSON object. It is **not CSV**. CSV is used only on the private UART link between the two boards, described at the end of this reference. The dashboard's WebSocket packet format is separate; see the [frontend guide](frontend.md).

## Connection and security

- The broker listens on TCP port `1883` without TLS.
- Copy `networker/creds.example.h` and `networker/mosquitto.example.conf` to the corresponding local configuration names, then set the broker host and credentials in `networker/creds.h`. Create `networker/mosquitto.passwd` locally for the broker.
- Do not commit credentials or password files. Use the tracked `networker/creds.example.h` as a template.
- Use a trusted network. MQTT credentials and messages are not encrypted on this listener.

## MQTT JSON telemetry

Each MQTT telemetry topic carries one JSON object. Keys identify the measurements; values are numbers or `null` where specified.

### Sensor readings

Topic: `bioreactor/sensors/data`

```json
{
  "temp": 30.10,
  "ph": 7.02,
  "rpm": 500,
  "elapsed_ms": 1234
}
```

`temp` and `ph` are numbers or JSON `null` when the controller reports an unavailable/faulty sensor reading. `rpm` and `elapsed_ms` are integers.

### Actuator state

Topic: `bioreactor/actuators/state`

```json
{
  "heater_on": 0,
  "motor_pwm": 310,
  "base_on": 0,
  "acid_on": 0,
  "elapsed_ms": 1234
}
```

The `*_on` values are `0` or `1`; `motor_pwm` is an integer from 0 to 1023. These are commanded output states, not measured current, heat, or fluid flow.

Both telemetry topics use QoS 0 and are not retained. The gateway publishes one sensor object and one actuator object for each valid controller line; the two messages can be lost independently.

`elapsed_ms` is milliseconds since networker startup; it resets on restart and wraps after about 49.7 days. It is not wall-clock time.

### Plain-text MQTT topics

Not every MQTT topic carries JSON. `bioreactor/status` carries plain-text `online` or `offline`; it is retained, and `offline` is the gateway's last-will value. This reports gateway connectivity, not controller or actuator health.

`bioreactor/controller/result` carries plain-text results such as `gateway: rejected`, `gateway: UART busy`, `controller: ok`, and `controller: rejected`. It uses QoS 0 and is not retained.

## Commands

Publish non-retained messages to:

| Topic | Payload | Accepted range/action |
| --- | --- | --- |
| `bioreactor/commands/setpoint/temp` | Numeric value, e.g. `30`; `temp 30` is also accepted | 25–35 °C |
| `bioreactor/commands/setpoint/ph` | Numeric value, e.g. `7.0`; `ph 7.0` is also accepted | pH 6–8 |
| `bioreactor/commands/setpoint/rpm` | Numeric value, e.g. `500`; `rpm 500` is also accepted | 250–1000 RPM, or `0` to stop stirring |
| `bioreactor/commands/control/stop` | `stop` | Stops all actuators |

The gateway converts accepted commands to newline-terminated UART commands. Full commands such as `temp 30`, `ph 7`, and `rpm 500` are also accepted on other live `bioreactor/commands/...` topics. Invalid, oversized, binary, or newline-containing payloads are rejected. Do not retain commands; a retained command could be replayed after reconnect.

Results on `bioreactor/controller/result` include `gateway: rejected`, `gateway: UART busy`, `controller: ok`, and `controller: rejected`. Results are not correlated to requests by an ID; send one command at a time if associating a result matters. A missing result means the outcome is unconfirmed.

Mock commands use `bioreactor/mock/broker-to-esp32/commands/#`. The networker logs them over USB and never forwards them to controller actuators.

## Mock sensor data

`bioreactor/mock/esp32-to-broker/sensors/data` uses the same four-field JSON sensor schema as the live topic. Mock publishers send QoS 1, non-retained messages with simulated `elapsed_ms`. `./scripts/mqtt/mock.sh` publishes every second, increments `elapsed_ms` by 1000, and varies temperature, pH, and RPM with bounded random drift; it does not model actual reactor dynamics. The networker mock publishers publish every 500 ms.

- `./networker/scripts/mock.sh` publishes mock sensor data and mock commands using local networker credentials.
- `./scripts/mqtt/mock.sh` publishes mock sensor data only, using `MQTT_BROKER`, `MQTT_USERNAME`, and `MQTT_PASSWORD` from the shell environment. `MQTT_BROKER` is required.

## Internal UART format (not MQTT)

The two Arduino Nano ESP32 boards use 115200 baud, 8N1, 3.3 V UART. Connect controller D1 TX to networker D0 RX, networker D1 TX to controller D0 RX, and connect ground. Both boards use 3.3 V signals, so no level translator is needed between them. The controller uses `Serial1`; native USB serial is separate and is not its command interface. See [Controller usage and connections](controller-wiring.md) for the full physical pin map.

The controller sends one newline-terminated CSV line per second over this serial link:

```text
temp_c,ph,rpm,heater_on,motor_pwm,base_on,acid_on
30.10,7.02,500,0,310,0,0
```

The networker requires exactly seven fields. A controller sensor value of `nan` is converted to JSON `null` in the MQTT sensor object. Malformed or oversized UART lines are discarded.

## Compatibility notes

- The Python MQTT receiver accepts finite numeric `temp`/`ph` values or JSON `null` when a sensor is unavailable. Missing values are forwarded to the dashboard as `null` and omitted from the receiver's numeric log.
- The receiver's warning ranges (temperature 18–30 °C, pH 3.0–7.5, RPM 500–1500) are diagnostic checks only; values outside them are warned about but retained. They are distinct from the controller's command-acceptance limits (temperature 25–35 °C, pH 6–8, RPM 250–1000 or 0) and neither set is a shared operating limit.
- The dashboard server subscribes to sensor, status, and mock-sensor topics. It maps `temp` to `temperature`, `ph` to `ph`, and `rpm` to `stirringSpeed`. It forwards retained gateway status as a separate WebSocket event; `unknown` means no status has been received or the backend has lost its MQTT connection. The dashboard separately reports WebSocket connectivity and sensor freshness, marking data stale after five seconds without a sensor packet while retaining the last readings. Gateway status is not controller or actuator health, and actuator-state telemetry is not forwarded. The WebSocket `timestamp` is the UTC time the backend receives the MQTT message; `elapsed_ms` remains available for sensor logging but is not a wall-clock timestamp.

See the [networker guide](networker.md), [broker connection guide](connecting.md), and [backend guide](backend.md) for setup details.
