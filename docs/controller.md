# Controller pins — Arduino Nano ESP32

Use the pin labels printed on the board. Disconnect power before wiring. Signals are 3.3 V. Arrows mean “connect to”.

## Network interface

- **D1 / TX** → networker **IO26** — sends readings.
- **D0 / RX** → networker **IO27** — receives commands.
- **GND** → networker **GND** — shared ground.

## Temperature

- **A3** → junction between the fixed resistor and thermistor — reads temperature.
- **3V3** → **10 kΩ fixed resistor** → **A3 junction** → **10 kΩ NTC** → **GND**.
- **D4** → heater driver **control input** — controls heating.
- **GND** → heater driver **ground**.

## Stirring

- **D2** → Hall sensor **pulse output** — reads motor speed.
- **D10** → motor driver **PWM/enable input** — controls motor speed.
- **GND** → Hall sensor and motor driver **grounds**.

## pH

- **Probe** → matching **pH amplifier** — never directly to the Nano.
- **A0** → resistor-divider junction — reads pH amplifier voltage.
- **Amplifier output** → **10 kΩ resistor** → **A0 junction** → **20 kΩ resistor** → **GND**. A0 must stay below 3.3 V; this divider is not safe for an arbitrary 5 V output.
- **D7** → base-pump driver **control input** — switches the base pump.
- **D8** → acid-pump driver **control input** — switches the acid pump.
- **GND** → amplifier and pump driver **grounds**.

## Before powering actuators

Disconnect power while wiring. Nano signals must stay within 0–3.3 V. Check module terminal labels, voltage ratings and polarity against the actual hardware.

Power the motor, heater and pumps through suitable drivers and external supplies, never from Nano pins, its 3V3 rail or a breadboard. Join non-isolated supply/driver grounds to Nano GND; keep high-current returns away from sensor wiring. Power the two boards by separate USB cables and do not join their supply rails.

A lost network connection does not stop running actuators. Keep a physical way to disconnect actuator power accessible, and enable one actuator at a time under supervision after wiring and calibration checks.

<details>
<summary>Driver requirements and calibration</summary>

- Heater: 3.3 V active-high driver supporting 20 kHz PWM, not a mechanical relay. A bare MOSFET needs a gate resistor and pull-down and must turn fully on at 3.3 V. Fit a hardware thermal cutoff. The duty cap assumes the original 12 V / 48 W heater, not any heater.
- Temperature: 10 kΩ NTC, beta 4225. Keep the divider resistor order shown above and check against a thermometer.
- Stirring: driver must accept 3.3 V active-high 7800 Hz PWM and handle starting/stall current. Set extra direction/enable inputs as its datasheet requires. Hall output must be 3.3 V compatible; an open-collector output can use the input pull-up. Verify 70 pulses per output revolution and tuning with the actual motor.
- pH: A0 must stay at or below 3.3 V including tolerances; the 10 kΩ/20 kΩ divider does not safely cover an arbitrary 0–5 V amplifier output. Calibrate with buffers before dosing. Current divider gain is 1.5, slope 3.79 and offset −0.14; circuit changes require recalibration.
- Pumps: 3.3 V active-high drivers with pull-downs and motor flyback protection. Label acid/base tubing and check flow using harmless liquid first.

</details>

<details>
<summary>Firmware setup and commands</summary>

Install Arduino CLI and the `esp32:esp32` core, then compile:

```sh
make controller
```

To upload, disconnect actuator power, find the controller port with `arduino-cli board list`, then use its actual port:

```sh
make upload-controller PORT=/dev/ttyACM0
```

Check sensor readings and confirm outputs are off before connecting actuator power. Send targets through the [MQTT guide](mqtt.md). The controller then regulates each enabled subsystem itself; pH dosing includes a mixing wait between doses. A pH fault needs a reboot to clear.

- `temp 30`: enable temperature control at 30 °C; accepts 25–35 °C.
- `rpm 500`: enable stirring at 500 RPM; accepts integer 250–1000 RPM.
- `rpm 0`: stop stirring.
- `ph 7.0`: enable pH control; accepts pH 6–8.
- `stop`: disable all actuators.

These are command limits, not verified safe operating limits. UART commands end with a newline and receive `# ok` or `# rejected`. Readings arrive once per second as CSV; the networker converts them to MQTT JSON.

Software check: `python3 controller/subsystems/test_subsystems.py`. This does not verify physical wiring or calibration.

</details>
