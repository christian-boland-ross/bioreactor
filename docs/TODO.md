# Bioreactor Dashboard – TODO

## Data Integration
- [ ] Connect Python processing code to Mosquitto MQTT broker.
- [ ] Replace fake sensor readings with real MQTT data.
- [ ] Confirm JSON data format matches the frontend.
- [ ] Handle missing, invalid or delayed sensor readings.
- [ ] Handle MQTT broker disconnections.

## Setpoint Controls
- [ ] Send setpoint requests from React to Python via WebSockets.
- [ ] Publish setpoint requests from Python to Mosquitto.
- [ ] Receive setpoint acceptance/rejection responses from Python.
- [ ] Update confirmed setpoints only after acceptance.
- [ ] Display pending, accepted and rejected states.
- [ ] Validate setpoint values.
- [ ] Prevent multiple simultaneous requests per parameter.

## Connection & Operating Status
- [ ] Implement automatic WebSocket reconnection.
- [ ] Detect stale or missing sensor data.
- [ ] Display bioreactor operating state (running, stopped, paused, error).

## Dashboard & Graphs
- [ ] Check graph timestamp formatting.
- [ ] Maintain a sensible graph history limit.
- [ ] Handle empty sensor data.
- [ ] Verify metric status indicators and operating limits.
- [ ] Improve loading and error messages.

## Testing & Finalisation
- [ ] Test with realistic sensor readings.
- [ ] Test rejected setpoint requests.
- [ ] Test backend and broker disconnections.
- [ ] Test invalid or incomplete JSON messages.
- [ ] Verify production build (`npm run build`).
- [ ] Remove unused MQTT.js frontend code and dependencies.
- [ ] Update README with setup and running instructions.