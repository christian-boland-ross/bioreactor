#pragma once
#include <Arduino.h>
#include "creds.h"

namespace Config {
constexpr uint32_t BAUD = 115200;
// DevKitC GPIOs avoid USB UART0 and the module-dependent GPIO16/17 pins.
constexpr uint8_t UART_RX = 26, UART_TX = 27;
constexpr uint32_t MQTT_RETRY_MS = 5000;
constexpr uint16_t SOCKET_TIMEOUT_SECONDS = 1;

constexpr int MQTT_PORT     = 1883;

constexpr char TOPIC_DATA[] = "bioreactor/sensors/data";
constexpr char TOPIC_ACTUATORS[] = "bioreactor/actuators/state";
constexpr char TOPIC_RESULT[] = "bioreactor/controller/result";
constexpr char TOPIC_STATUS[] = "bioreactor/status";
constexpr char TOPIC_COMMANDS[] = "bioreactor/commands/#";
constexpr char TOPIC_MOCK_COMMANDS[] = "bioreactor/mock/broker-to-esp32/commands/#";
constexpr char LIVE_COMMAND_ROOT[] = "bioreactor/commands";

}  // namespace Config
