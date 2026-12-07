# Known gaps and next steps

## Data integration

- [x] Connect the MQTT receiver or gateway feed to the dashboard WebSocket server.
- [x] Map MQTT sensor fields to the dashboard packet schema; use backend UTC receive time because `elapsed_ms` is uptime, not wall-clock time.
- [x] Represent unavailable temperature/pH readings as `null`; show them as unavailable and chart gaps.
- [x] Document that receiver warning ranges are diagnostics, while controller setpoint ranges are command-acceptance limits; neither is a shared operating limit.
- [x] Define stale-data behavior and gateway-status reporting. The dashboard distinguishes WebSocket connectivity, gateway MQTT connectivity, and sensor-data freshness; actuator operating state is not yet reported.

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