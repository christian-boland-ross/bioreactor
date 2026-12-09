# Controller: Nano ESP32 usage and connections

This guide is for the **Arduino Nano ESP32 with headers, ABX00083**, using the ESP32-S3 and **3.3 V GPIO**. The networker firmware also targets a Nano ESP32. Pre-soldered headers change how the board plugs into the circuit, not its logic voltage or firmware target. See [How the controller works](controller.md) for the subsystem lifecycle and algorithms.

## One shared pin map

These are board silk-screen labels, not microcontroller package pin numbers. Firmware uses `D0`, `D1`, `D2`, etc. explicitly because bare numeric pin values can mean different pins under the Nano ESP32 pin-numbering modes. Match the silk-screen labels.

| Subsystem | Controller pin | Connect to | Firmware owner |
| --- | --- | --- | --- |
| **Stirring** | **D2** — input with pull-up | Hall sensor pulse output, conditioned to 0–3.3 V | `stirring.cpp` |
| **Stirring** | **D10** — PWM output | Stirring motor driver's PWM/enable input | `stirring.cpp` |
| **Temperature** | **A3** — analog input | Junction of the fixed 10 kΩ resistor and NTC | `temperature.cpp` |
| **Temperature** | **D4** — PWM output | Heater MOSFET/driver control input | `temperature.cpp` |
| **pH** | **A0** — analog input | Junction of the pH amplifier's 10 kΩ / 20 kΩ divider | `ph.cpp` |
| **pH** | **D7** — active-high output | Base-pump driver's control input | `ph.cpp` |
| **pH** | **D8** — active-high output | Acid-pump driver's control input | `ph.cpp` |
| **Network interface** | **D0 / RX** — input | Networker **D1 / TX**, directly (both 3.3 V) | `interface.cpp` / `Serial1` |
| **Network interface** | **D1 / TX** — output | Networker **D0 / RX**, directly (both 3.3 V) | `interface.cpp` / `Serial1` |
| **Shared ground** | **GND** | Sensor grounds, driver logic grounds, external DC supply negative and networker GND | All |
| **Sensor power** | **3V3** | Thermistor divider top; compatible low-current sensor modules as specified by their datasheets | Sensors |

The **stirring subsystem** consists of the motor, its driver and Hall feedback. The **temperature subsystem** consists of the thermistor divider, heater and heater driver. The **pH subsystem** consists of the probe/amplifier, its input divider and both dosing pumps/drivers. The **network interface** is the UART link to the separate ESP32 gateway. The pins above are all on the controller board; the crossed UART destinations are on the networker board.

D3, D5, D6, D9, D11–D13, A1/A2 and A4–A7 are unassigned by this controller. Keep the built-in LED and SPI/I²C roles in mind before allocating them elsewhere. The existing subsystem assignments fit on one Nano ESP32 without any duplicate pins.

D2 captures Hall edges with an interrupt. D10 uses LEDC channel 0 at **7800 Hz, 10-bit PWM**; D4 uses channel 2 at **20 kHz, 10-bit PWM**. Channels 0/1 share a timer on the ESP32, so the heater uses channel 2 to preserve its different frequency. PWM values run from 0 to 1023 without AVR-style scaling. The source supports ESP32 Arduino core 2.x and 3.x LEDC APIs.

## Before connecting power

The source identifies signal roles but does not identify the exact motor driver, Hall sensor, pH amplifier, pump models or MOSFET modules. Verify their connector labels, supply voltage, input polarity and current ratings against their datasheets. Wire by terminal function, not by wire colour or an assumed module pin order.

Use an external DC supply rated for the heater, motor and pumps, with suitable fusing and wiring. **Do not power those loads from Nano pins, its 3V3 rail or a solderless breadboard.** The original heater is described as 12 V / 48 W; only use that supply assumption if the fitted heater matches. Other loads may need different supplies. Keep high-current returns away from analog sensor ground wiring, joining the non-isolated circuit grounds at the supply/driver reference point.

Power the Nano ESP32 through a suitable USB-C supply or another method allowed by its board documentation. This board has no classic Nano 5V pin: VBUS follows USB power when available and is not a 3.3 V sensor supply. Do not connect actuator supply voltage to 3V3 or signal pins. Do not tie the independently powered boards' 5 V/3.3 V supply rails together. Keep actuator power disconnected during initial sensor and firmware checks.

## Stirring subsystem: motor and Hall feedback

1. Connect the motor supply to the motor driver's power input and the motor leads to its load outputs. The driver must be rated for motor starting/stall current and accept 3.3 V active-high PWM at 7800 Hz.
2. Connect Nano **D10** to the driver's PWM/enable input and Nano **GND** to driver logic ground. If the driver needs separate direction or enable signals, configure those for the intended fixed direction using its datasheet; this firmware provides only one PWM signal.
3. Supply the Hall sensor at its rated voltage; connect sensor ground to Nano GND and its pulse output to **D2**. For a compatible open-collector output, the configured `INPUT_PULLUP` pulls the signal to 3.3 V. A push-pull sensor must tolerate that circuit and produce valid Nano logic levels. Never feed a 5 V or 12 V Hall output into D2; use appropriate conditioning.
4. Confirm the assembled sensor/gearing produces **70 rising edges per output revolution**. If it does not, update `PULSES_PER_REV` before using RPM feedback.

The code preserves the original PI/feedforward values and 10-bit motor PWM. Check driver compatibility and tuning under the actual impeller/load before normal operation. A motor with no valid Hall feedback is stopped after the startup grace period.

## Temperature subsystem: thermistor and heater

Wire the thermistor divider exactly in this order:

```text
Nano 3V3 --- fixed 10 kΩ ----+---- NTC 10 kΩ at 25 °C ---- GND
                           |
                           A3
```

The fixed resistor goes above the measurement node; the NTC goes below it. The firmware explicitly selects 12-bit ADC readings (0–4095), uses the retained nominal 3.3 V conversion model and beta 4225 K, and rejects rail readings. ESP32 ADC response is not an ideal linear reference; check the actual thermistor curve and ADC calibration against an independent thermometer. Reversing the resistor and NTC invalidates the calculation.

For a compatible bare low-side N-channel MOSFET circuit:

```text
External +12 V ---- heater ---- MOSFET drain
External GND ----------------- MOSFET source ---- Nano GND
Nano D4 ---- gate resistor ---- MOSFET gate
MOSFET gate ---- pull-down resistor ---- MOSFET source
```

Use a MOSFET specified to turn fully on at a 3.3 V gate drive, with current/thermal ratings suitable for the heater. Typical starting values are a 100–220 Ω gate resistor and a 10 kΩ gate-to-source pull-down; verify the selected device/driver requirements. The pull-down keeps the load off while the Nano resets and its pins are inputs. For an assembled driver module, use its labelled control/power/load terminals instead of assuming it exposes a bare MOSFET gate. It must accept 3.3 V active-high control and support 20 kHz PWM; a mechanical relay is unsuitable for this output.

D4 switches between off and a capped duty of **639/1023** (about 62%). That is nominally about 30 W average for the original 48 W / 12 V resistive heater, not a universal power or temperature limit. Verify the fitted NTC, heater ratings, sensor placement and temperature against an independent thermometer. Provide a hardware thermal cutoff appropriate to the apparatus: software alone cannot shut down a shorted MOSFET or a hung controller.

## pH subsystem: probe, amplifier and dosing pumps

A pH electrode must connect to its matching high-impedance **pH interface/amplifier module**, not directly to the Nano ADC. Power that module as its datasheet specifies. Connect its ground to Nano GND, and its analog voltage output through the retained divider:

```text
pH module analog OUT ---- 10 kΩ ----+---- 20 kΩ ---- GND
                                   |
                                   A0
```

A0 sees two thirds of the module output. The firmware multiplies the measured voltage by 1.5 to recover module output voltage, then applies slope 3.79 and offset −0.14. Keep A0 within 0–3.3 V; verify the amplifier's actual output range before connection. The retained calculation approximates voltage as `raw × 3.3 / 4095`, so ESP32 ADC response affects pH calibration. A 5 V module output becomes about 3.33 V through the ideal 10 kΩ/20 kΩ divider, which exceeds 3.3 V; this divider is not sufficient protection for an arbitrary 0–5 V output. Confirm the maximum output including tolerances, or use suitable conditioning and update the gain/calibration before connection. Calibrate with known buffer solutions before enabling dosing; do not remove the divider without also changing `DIVIDER_GAIN` and recalibrating.

Connect **D7** to the base-pump driver's active-high control input, and **D8** to the acid-pump driver's active-high control input. Both drivers must accept 3.3 V logic and turn fully off at LOW. Connect each pump to its external rated DC supply through its own suitable driver. For bare MOSFET drivers, use the same low-side arrangement as the heater, with a gate resistor and pull-down on each channel. DC pump motors require flyback suppression: a suitably rated diode across the motor has its cathode at supply positive and anode at the switched negative terminal, unless the driver already provides the specified protection. Follow the stirring driver's suppression instructions too.

Keep acid and base tubing labelled and verify which fluid each pump delivers. `HIGH` means on in the code; an active-low relay module will invert the behavior and is unsuitable without a deliberate firmware/interface change. Initially test pumps with harmless liquid and measure flow: a one-second electrical pulse does not establish a known chemical dose.

## Network interface: controller-to-networker UART

Both ends use **115200 baud, 8 data bits, no parity, 1 stop bit**. For two Nano ESP32 boards, connect directly with TX crossed to RX and a common ground:

```text
Controller D1 TX (3.3 V) ---------------- Networker D0 RX
Controller D0 RX (3.3 V) ---------------- Networker D1 TX
Controller GND ------------------------- Networker GND
```

No voltage translation is needed between these two 3.3 V boards. Keep the wires short, and do not apply 5 V UART or RS-232 signals. Power both boards appropriately; prevent signal back-powering if one board is unpowered. Do not join independently powered supply rails just to establish UART; join ground.

The controller uses **`Serial1` on D0/D1**. Native USB serial (`Serial`) is separate, so the classic Nano's USB-to-UART contention instructions do not apply. The sketch does not parse commands or print telemetry over USB. Opening a USB serial monitor therefore does not provide the controller command interface. The networker already bridges MQTT to this UART. If using a separate **3.3 V USB-UART adapter**, disconnect the networker's TX/RX first, cross the adapter TX/RX to the controller RX/TX and connect ground; do not power the board through an arbitrary adapter supply pin.

The gateway pin map is `UART_RX = D0`, `UART_TX = D1` in `networker/config.h`. A different ESP32 networker board requires checking/updating those definitions for that board.

## Build and upload

From the repository root, install Arduino CLI and its ESP32 core if needed:

```sh
arduino-cli core install esp32:esp32
make controller
python3 controller/subsystems/test_subsystems.py
```

Both firmware targets use **`esp32:esp32:nano_nora`**. `make network` builds the gateway and also requires PubSubClient and local `networker/creds.h`; see [Networker setup](networker.md). No AVR core or old Nano bootloader selection is needed. Firmware source files remain in their Arduino sketch directories.

In Arduino IDE, select **Arduino Nano ESP32**. In Tools → Pin Numbering, either numbering mode works for the explicit `D...`/`A...` constants used here; the diagrams always refer to board labels. Do not replace these constants with unverified bare GPIO numbers.

For an intentional upload, disconnect actuator power, identify the controller's USB port (`arduino-cli board list`), then run:

```sh
make upload-controller PORT=/dev/ttyACM0
```

Port names vary. This command uploads firmware; compiling and running host tests do not. USB is independent of `Serial1`, so there is no classic Nano USB bridge to isolate; keep loads off during resets or uploading.

## Commands and first use

With actuator power disconnected, receive telemetry through the gateway or the separate 3.3 V USB-UART adapter described above. For an adapter, select 115200 baud and newline command endings. On `Serial1`, expect a CSV line about once a second:

```text
temp_c,ph,rpm,heater_on,motor_pwm,base_on,acid_on
```

The first line above names the fields; the firmware sends values only, for example `25.10,7.02,0,0,0,0,0`. Missing readings are `nan`. Check the readings against independent measurements and confirm all outputs are off before enabling loads.

| Newline-terminated command | Effect |
| --- | --- |
| `rpm 500` | Enable stirring at 500 RPM; accepted range 250–1000 integer RPM. |
| `rpm 0` | Stop stirring only. |
| `temp 30` | Enable heater regulation to 30 °C; accepted range 25–35 °C. |
| `ph 7.0` | Enable pH control; accepted range 6–8. |
| `stop` | Disable all three subsystems and switch their outputs off. |

Replies are `# ok` or `# rejected`. A rejected UART command leaves the current setpoints unchanged. Boot leaves all actuators disabled; a valid target enables only its subsystem. A pH fault latches until reinitialization/reboot; a normal stop does not reset dose counts or eliminate mixing time. See [How it works](controller.md) for timing and fault behavior.

Once physical checks and calibration are complete, enable one actuator at a time under supervision. If using the test adapter, disconnect its TX/RX and reconnect the gateway's crossed 3.3 V UART wires. Send commands through the existing MQTT interface described in [MQTT_REFERENCE.md](MQTT_REFERENCE.md). The dashboard's setpoint widgets currently simulate changes and do not command this hardware.

Loss of UART/MQTT connectivity does not stop an already running actuator, and `stop` depends on functioning firmware and communication. Keep a physical means of disconnecting actuator power accessible.

## References and verification boundary

The board identity and voltages follow the [Arduino Nano ESP32 with headers product page](https://store.arduino.cc/products/nano-esp32-with-headers) and [Nano ESP32 manual](https://docs.arduino.cc/tutorials/nano-esp32/cheat-sheet/). See [Nano ESP32 pin numbering](https://docs.arduino.cc/tutorials/nano-esp32/pin-setup/) and the [ESP32 core 2.x to 3.x API migration guide](https://docs.espressif.com/projects/arduino-esp32/en/latest/migration_guides/2.x_to_3.0.html) for numbering and LEDC differences.

This map resolves firmware pin allocation. It does not verify a particular module's terminal order, electrical ratings, calibration, chemical dose size or the assembled circuit. Those remain physical checks against the actual hardware.
