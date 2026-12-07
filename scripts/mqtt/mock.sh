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
  local temp_centi=$((2300 + RANDOM % 501))
  local ph_centi=$((650 + RANDOM % 61))
  local rpm=$((900 + RANDOM % 401))

  while true; do
    printf '{"temp":%d.%02d,"ph":%d.%02d,"rpm":%d,"elapsed_ms":%s}\n' \
      "$((temp_centi / 100))" "$((temp_centi % 100))" \
      "$((ph_centi / 100))" "$((ph_centi % 100))" \
      "$rpm" "$elapsed_ms"
    sleep 1
    elapsed_ms=$((elapsed_ms + 1000))
    if (( elapsed_ms > 4294967295 )); then
      elapsed_ms=0
    fi

    temp_centi=$((temp_centi + RANDOM % 31 - 15))
    ph_centi=$((ph_centi + RANDOM % 7 - 3))
    rpm=$((rpm + RANDOM % 81 - 40))

    if (( temp_centi < 2200 )); then temp_centi=2200; fi
    if (( temp_centi > 2800 )); then temp_centi=2800; fi
    if (( ph_centi < 640 )); then ph_centi=640; fi
    if (( ph_centi > 720 )); then ph_centi=720; fi
    if (( rpm < 800 )); then rpm=800; fi
    if (( rpm > 1400 )); then rpm=1400; fi
  done
}

echo "Publishing QoS 1 JSON mock readings to $MQTT_MOCK_TOPIC"
publisher_pid=""

stop_publisher() {
  trap - EXIT INT TERM
  if [[ -n "$publisher_pid" ]] && kill -0 "$publisher_pid" 2>/dev/null; then
    kill "$publisher_pid" 2>/dev/null || true
  fi
  if [[ -n "$publisher_pid" ]]; then
    wait "$publisher_pid" 2>/dev/null || true
  fi
}

trap stop_publisher EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

publish_readings | mosquitto_pub "${mosquitto_args[@]}" &
publisher_pid=$!
wait "$publisher_pid"
