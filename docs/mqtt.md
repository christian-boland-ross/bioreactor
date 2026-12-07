# MQTT

The MQTT receiver follows the [MQTT protocol reference](MQTT_REFERENCE.md). Live and mock readings use the four-field sensor JSON payload; status uses plain-text `online` or `offline`.

## Configure the receiver

Set the broker values in `backend/.env`:

```dotenv
MQTT_BROKER=your-broker-address
MQTT_PORT=1883
MQTT_USERNAME=your-username
MQTT_PASSWORD=your-password
MQTT_CLIENT_ID=unique-client-id
```

Then run the receiver from `backend/`:

```bash
python -m bioreactor.mqtt.client
```

Sensor values outside the receiver's expected ranges are retained and logged with a warning. The MQTT receiver is currently separate from the WebSocket demo server. Its expected warning ranges differ from the controller's accepted command ranges; see [known gaps](TODO.md).

## Publish mock readings

The mock publisher requires the Mosquitto client tools (`mosquitto_pub`). It publishes mock JSON readings to the reference mock topic every 500 ms. Run it from the repository root:

```bash
export MQTT_BROKER=your-broker-address
export MQTT_PORT=1883
export MQTT_USERNAME=your-username
export MQTT_PASSWORD=your-password
./scripts/mqtt/mock.sh
```

The script reads connection settings from the shell environment, not from `backend/.env`. Set `MQTT_BROKER` explicitly; the script exits with an error if it is unset.
