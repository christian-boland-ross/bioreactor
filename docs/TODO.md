# Known gaps and next steps

## Data integration

- [ ] Connect the MQTT receiver or gateway feed to the dashboard. The dashboard currently reads synthetic WebSocket packets; it does not display broker data.
- [ ] Define and implement an adapter between the MQTT sensor schema (`temp`, `ph`, `rpm`, `elapsed_ms`) and the dashboard WebSocket schema (`timestamp`, `temperature`, `ph`, `stirringSpeed`).
- [ ] Agree how unavailable temperature/pH readings are represented. The gateway publishes JSON `null` for these readings, but the Python MQTT receiver currently rejects `null`.
- [ ] Reconcile receiver warning ranges with the controller's accepted setpoint ranges. They describe different things and must not be presented as one shared operating limit.
- [ ] Define stale-data behavior and operating-state reporting.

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