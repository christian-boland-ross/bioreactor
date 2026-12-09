#ifndef CREDS_H
#define CREDS_H

namespace Config {

// Template for local secrets. Copy this file to creds.h and fill in your
// own values. Keep local changes private when sharing the project. See
// networker/README.md for setup details.

// Wi-Fi the ESP32 joins (must be the same network as the laptop/broker).
constexpr char WIFI_SSID[] = "YOUR_WIFI_SSID";
constexpr char WIFI_PASSWORD[] = "YOUR_WIFI_PASSWORD";

// Laptop Mosquitto broker: set this to the host laptop's current Wi-Fi IPv4 address.
constexpr char MQTT_HOST[] = "YOUR_BROKER_IP";
constexpr char MQTT_USER[] = "bioreactor";
constexpr char MQTT_PASSWORD[] = "YOUR_MQTT_PASSWORD";

}  // namespace Config

#endif
