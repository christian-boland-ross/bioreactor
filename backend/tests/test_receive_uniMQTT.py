
import paho.mqtt.client as mqtt
import json

BROKER = "engf0001.cs.ucl.ac.uk"
PORT = 1883
TOPIC = "bioreactor_sim/nofaults/telemetry/summary"


def on_connect(client, userdata, flags, reason_code, properties):
    print("Connected:", reason_code)
    client.subscribe(TOPIC)


def on_message(client, userdata, msg):
    print("\nRaw MQTT message:")
    print(msg.payload.decode("utf-8"))

    try:
        data = json.loads(msg.payload.decode("utf-8"))

        print("\nParsed JSON:")
        print(json.dumps(data, indent=4))

    except json.JSONDecodeError:
        print("Message is not valid JSON")


client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2
)

client.on_connect = on_connect
client.on_message = on_message

if __name__ == "__main__":
    client.connect(BROKER, PORT, 60)
    print("Waiting for telemetry...")
    client.loop_forever()
