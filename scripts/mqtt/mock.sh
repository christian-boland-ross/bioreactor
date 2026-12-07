#!/usr/bin/env bash
set -Eeuo pipefail

MQTT_BROKER="${MQTT_BROKER:-}"
MQTT_PORT="${MQTT_PORT:-1883}"
MQTT_USERNAME="${MQTT_USERNAME:-}"
MQTT_PASSWORD="${MQTT_PASSWORD:-}"
MQTT_MOCK_TOPIC="${MQTT_MOCK_TOPIC:-bioreactor/mock/esp32-to-broker/sensors/data}"

if [[ -z "$MQTT_BROKER" ]]; then
  echo "Error: set MQTT_BROKER to the broker host or IP address." >&2
  exit 1
fi

if ! command -v mosquitto_pub >/dev/null 2>&1; then
  echo "Error: install the Mosquitto client tools to use this script." >&2
  exit 1
fi

if [[ -n "$MQTT_PASSWORD" && -z "$MQTT_USERNAME" ]]; then
  echo "Error: MQTT_USERNAME is required when MQTT_PASSWORD is set." >&2
  exit 1
fi

mosquitto_args=(
  -h "$MQTT_BROKER"
  -p "$MQTT_PORT"
  -q 1
  -t "$MQTT_MOCK_TOPIC"
  -l
)

if [[ -n "$MQTT_USERNAME" ]]; then
  mosquitto_args+=(-u "$MQTT_USERNAME")
fi

if [[ -n "$MQTT_PASSWORD" ]]; then
  mosquitto_args+=(-P "$MQTT_PASSWORD")
fi

publish_readings() {
  local elapsed_ms=0

  while true; do
    printf '{"temp":25.40,"ph":6.80,"rpm":1200,"elapsed_ms":%s}\n' "$elapsed_ms"
    sleep 0.5
    elapsed_ms=$((elapsed_ms + 500))
    if (( elapsed_ms > 4294967295 )); then
      elapsed_ms=0
    fi
  done
}

echo "Publishing QoS 1 JSON mock readings to $MQTT_MOCK_TOPIC"
publish_readings | mosquitto_pub "${mosquitto_args[@]}"
