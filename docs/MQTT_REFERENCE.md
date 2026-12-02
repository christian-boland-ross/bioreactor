# MQTT Sensor Receiver Reference

## Connection

| Setting | Value |
| --- | --- |
| Broker host | `10.95.86.109` (configured laptop Wi-Fi IP; confirm if it changes) |
| Port | `1883` (MQTT over TCP without TLS) |
| Username | `bioreactor` |
| Password | `bioreactor123` |

Connect on the same local network and use a unique MQTT client ID.

## Live Sensor Data

Subscribe to `bioreactor/sensors/data`.

Each MQTT payload is a JSON object with exactly these four key-value pairs:

```json
{
  "temp": 25.40,
  "ph": 6.80,
  "rpm": 1200,
  "elapsed_ms": 1000
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `temp` | Decimal | Temperature in degrees Celsius, two decimal places |
| `ph` | Decimal | pH, two decimal places |
| `rpm` | Integer | Motor speed in revolutions per minute |
| `elapsed_ms` | Integer | Milliseconds since the gateway's startup timer began |

The example represents 25.40 degrees Celsius, pH 6.80, and 1200 RPM at 1000 ms. The field names, types, and meanings are listed in the table above.

There is no header row, timestamp/date, or unit text in the payload. All sensor values arrive together on this topic; the current gateway sketch has no separate live temperature, pH, or RPM topics.

## Timing and Validation

- The gateway publishes once per successfully parsed input line from the sensor board over `Serial2`. There is no fixed live publishing interval.
- Live sensor messages use QoS 0 and are not retained. A new subscriber waits for the next reading, and messages can be lost during disconnection. Resubscribe after reconnecting.
- Expected ranges:
  - Temperature: 18-30 degrees Celsius
  - pH: 3.0-7.5
  - RPM: 500-1500
- Out-of-range readings are still published in the same format, with no validity flag. Validate them in the receiving application.
- The elapsed timer starts in setup before the Wi-Fi/MQTT connection, resets on restart, and wraps after approximately 49.7 days. It is not a wall-clock time.

## Gateway Status

Subscribe to `bioreactor/status`.

The plain-text payload is `online` or `offline`. Status is retained, so a new subscriber can immediately receive the last status. The gateway publishes `online` after connecting; `offline` is the broker's last-will message after it detects an unexpected disconnect.

## Receiving Example

With the Mosquitto client tools installed, run:

```sh
mosquitto_sub -h 10.95.86.109 -p 1883 -u bioreactor -P bioreactor123 -v \
  -t 'bioreactor/sensors/data' \
  -t 'bioreactor/status'
```

The `-v` option prints the topic followed by its payload:

```text
bioreactor/sensors/data {"temp":25.40,"ph":6.80,"rpm":1200,"elapsed_ms":1000}
bioreactor/status online
```

## Mock Data for Testing

Subscribe to `bioreactor/mock/esp32-to-broker/sensors/data`. The payload uses the same four JSON key-value pairs as live sensor data. Mock messages use QoS 1 (unlike live QoS 0) and are not retained.

Run `./scripts/mqtt/mock.sh` from the project directory to generate mock readings about every 500 ms. The mock timer starts at 0 and increments by 500 per cycle; it is simulated, not measured elapsed time.

The script uses the reference broker host by default. Set `MQTT_BROKER`, `MQTT_PORT`, `MQTT_USERNAME`, or `MQTT_PASSWORD` in the environment to override connection settings.

```sh
mosquitto_sub -h 10.95.86.109 -p 1883 -u bioreactor -P bioreactor123 -v \
  -t 'bioreactor/mock/esp32-to-broker/sensors/data'
```

The mock topic is separate from live data. To receive sensor readings, subscribe to the sensor topics above. `bioreactor/commands/#` carries commands sent to the gateway, not sensor readings.

## Sources

- `Bioreactor.ino`
- `mosquitto.conf`
- `scripts/mqtt/mock.sh`
