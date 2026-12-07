# Connecting to the MQTT broker

The Mosquitto broker runs on one laptop. The networker ESP32 and client devices connect to that laptop over the same trusted local network or phone hotspot. Networks that isolate clients may block device-to-device traffic.

This is a LAN-facing broker setup, separate from the loopback-only broker that `./run.sh` starts when no local broker exists. That newly started demo broker cannot accept connections from the ESP32 or other computers; if the launcher reuses an existing broker, its existing network binding applies.

## Host setup

1. Install Mosquitto and the Mosquitto client tools. On Ubuntu/Debian:

   ```sh
   sudo apt update
   sudo apt install mosquitto mosquitto-clients
   ```

2. Copy `networker/creds.example.h` to `networker/creds.h` and `networker/mosquitto.example.conf` to `networker/mosquitto.conf` once per local setup. Set the Wi-Fi and broker details in local `creds.h`; keep both local configuration files ignored by Git. Update them only when the network or credentials change.
3. Configure the broker listener in `networker/mosquitto.conf` for the laptop's current local IP. The example listens on loopback only. On Windows, run `.\networker\scripts\windows\set-broker-ip.ps1`; on other systems, edit the listener address manually. Create `networker/mosquitto.passwd` locally with `mosquitto_passwd -c networker/mosquitto.passwd bioreactor`; never commit it.
4. Allow inbound TCP port 1883 in the host firewall, if required.
5. Start the broker from the repository root:

   ```sh
   ./networker/scripts/broker.sh
   ```

   The package may already have started a system Mosquitto service on port 1883. If this command reports that the port is in use, stop that service with `sudo systemctl stop mosquitto` before retrying.

6. Configure `MQTT_HOST` in `networker/creds.h` to the same laptop IP, then compile and upload the networker:

   ```sh
   make upload PORT=/dev/ttyACM0
   ```

The networker uses the configured Wi-Fi and broker credentials. Recheck the laptop IP after reconnecting to a hotspot; it can change.

## Client setup

Clients need Mosquitto's client tools, not a local broker. Ask the host for its current IP and credentials, then connect while on the same network:

```sh
mosquitto_sub -h <HOST_IP> -p 1883 -u <MQTT_USER> -P '<MQTT_PASSWORD>' -v -t 'bioreactor/#'
```

Replace the placeholders locally; do not put real values in this guide or commit them. The project's `networker/scripts/watch.sh` can also watch traffic after a local `networker/creds.h` is configured.

## Windows

With Mosquitto installed, run the broker or watcher from the repository root:

```powershell
.\networker\scripts\windows\broker.ps1
.\networker\scripts\windows\watch.ps1
```

The host can refresh its local broker IP settings with:

```powershell
.\networker\scripts\windows\set-broker-ip.ps1
```

The broker uses MQTT over TCP without TLS. Use it only on a trusted network; the account password does not encrypt traffic.

For topics, payloads, and delivery behavior, see the [MQTT and UART protocol reference](MQTT_REFERENCE.md).
