# Known gaps and next steps

## Setpoint integration

- [ ] Replace simulated frontend setpoint acceptance with requests to a backend service.
- [ ] Connect the backend service to the gateway's command topics and correlate replies; current MQTT command results have no request ID.
- [ ] Display pending, accepted, rejected, and unconfirmed command states.
- [ ] Agree and validate user-facing limits before enabling live controls.

## Verification

- [ ] Run firmware checks and compile both boards with the supported Arduino ESP32 core versions.
- [ ] Verify UART wiring, sensor calibration, actuator polarity, and behavior under the actual hardware load.
- [ ] Test the complete MQTT-to-dashboard path, including malformed data, unavailable sensors, broker disconnects, and rejected commands.
- [ ] Confirm the Python MQTT receiver's behavior against the gateway's full telemetry contract.