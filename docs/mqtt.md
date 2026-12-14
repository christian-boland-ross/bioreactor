# MQTT broker

Mosquitto runs on one computer and passes messages between the networker and backend. Everyone uses that computer's IP address and MQTT account on the same trusted Wi-Fi/hotspot.

## Join an existing broker

Ask the host for its IP, username and password. Put them in `networker/creds.h` for the gateway and `backend/.env` for the backend; see their system guides. You do not need to start another broker.

To use the bundled watcher/mock scripts, also copy `networker/mosquitto.example.conf` to `networker/mosquitto.conf` if missing, and set its listener to the broker IP and port. These scripts read the destination there and the account from `creds.h`.

```sh
./networker/scripts/watch.sh
```

## Host a broker

Install Mosquitto and its client tools (`mosquitto mosquitto-clients` on Ubuntu/Debian).

1. Copy `networker/mosquitto.example.conf` to `networker/mosquitto.conf` if missing.
2. Set the listener to this computer's LAN IP, for example:

   ```conf
   listener 1883 192.168.1.50
   allow_anonymous false
   password_file networker/mosquitto.passwd
   ```

3. Only when creating a new password file, run `mosquitto_passwd -c networker/mosquitto.passwd bioreactor`. Use that account/password in the client settings. For an existing password file, omit `-c` to avoid replacing it.
4. Allow inbound TCP 1883 if the firewall blocks it, then start:

   ```sh
   ./networker/scripts/broker.sh
   ```

If port 1883 is busy, check for an existing broker before starting another. Keep local configuration and password files out of Git. This connection has no encryption; use a trusted network.

Windows equivalents are `networker/scripts/windows/broker.ps1`, `watch.ps1` and `mock.ps1`. On the host, `set-broker-ip.ps1` updates the local listener and `MQTT_HOST` together when its IP changes; then restart the broker and rebuild/upload the networker.

## Messages

This is the shared MQTT/UART reference. Normal use only needs these topics:

The backend subscribes only to its configured sensor topic (`MQTT_SENSOR_TOPIC`). In the local demo, `run.sh` points it at the mock-data topic; it does not subscribe to gateway status or actuator-state topics.

- `bioreactor/sensors/data`: JSON readings, e.g. `{"temp":30.1,"ph":7.02,"rpm":500,"elapsed_ms":1234}`. Temperature/pH can be `null` when unavailable. RPM and elapsed time are integers.
- `bioreactor/actuators/state`: JSON outputs, e.g. `{"heater_on":0,"motor_pwm":310,"base_on":0,"acid_on":0,"elapsed_ms":1234}`. On/off flags are 0 or 1; PWM is 0–1023. These are commanded states, not proof the hardware worked.
- `bioreactor/status`: retained text `online` or `offline`. Offline is also the gateway's last will; detection takes time. This describes gateway MQTT connectivity only.
- `bioreactor/controller/result`: text such as `controller: ok`, `controller: rejected`, `gateway: rejected` or `gateway: UART busy`.

Sensor, actuator and result messages use QoS 0 and are not retained; they can be lost independently. Readings are not buffered while disconnected. `elapsed_ms` is networker uptime, resets on restart and wraps after about 49.7 days.

The board-to-board link uses newline-ended CSV at 115200 baud, 8N1, 3.3 V:

```text
temperature,ph,rpm,heater_on,motor_pwm,base_on,acid_on
30.10,7.02,500,0,310,0,0
```

The first line names the fields; only values are sent. Exactly seven fields are required. Sensor `nan` becomes MQTT `null`; malformed/oversized lines are dropped. UART wiring is in the controller and networker guides.

## Commands

These can operate real hardware. Publish without retention:

- `bioreactor/commands/setpoint/temp`: send `30` for 30 °C; accepts 25–35.
- `bioreactor/commands/setpoint/ph`: send `7.0`; accepts 6–8.
- `bioreactor/commands/setpoint/rpm`: send `500`; accepts integer 250–1000, or 0 to stop stirring.
- `bioreactor/commands/control/stop`: send `stop` to stop all actuators.

Full text commands such as `temp 30` also work under `bioreactor/commands/#`. Commands must be printable, nonempty text shorter than 40 bytes, without embedded newlines; the expanded UART command must fit too. Invalid commands are rejected. Limits describe accepted commands, not proven safe operating conditions.

Do not retain commands: reconnecting could replay them. Send one at a time if matching replies matters; results have no request ID, and a missing result leaves the outcome unconfirmed. Network stop commands need a working connection; they do not replace a physical power cutoff.

## Mock data

`./networker/scripts/mock.sh` sends readings and commands on separate mock topics about every 500 ms:

- `bioreactor/mock/esp32-to-broker/sensors/data`: same sensor JSON, QoS 1, not retained.
- `bioreactor/mock/broker-to-esp32/commands/#`: the gateway logs these without operating actuators.

The root `./run.sh` demo starts `scripts/mqtt/mock.sh`, which generates synthetic sensor readings once per second and publishes them to `bioreactor/mock/esp32-to-broker/sensors/data`. This is a separate, sensor-only publisher; it does not read hardware or send actuator commands. `run.sh` starts it when local demo mode is selected, using a local-only broker if one is needed. Mock data checks software connections, not physical hardware.
