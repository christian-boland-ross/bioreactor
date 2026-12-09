# Controller: how it works

The controller runs the stirring motor, heater and pH dosing pumps on one **Arduino Nano ESP32 with headers (ABX00083, ESP32-S3, 3.3 V GPIO)**. `controller/controller.ino` coordinates them; each subsystem owns its hardware, state and control algorithm. For physical connections, building and commands, read [Controller usage and wiring](controller-wiring.md). [MQTT_REFERENCE.md](MQTT_REFERENCE.md) defines the UART/MQTT contract.

## Files and responsibilities

| Part | File | Hardware owned | Responsibility |
| --- | --- | --- | --- |
| Coordinator | `controller/controller.ino` | No subsystem pins directly | Calls initialization once, then repeatedly services the interface and all three subsystems. |
| Network interface | `controller/interface.h` / `.cpp` | D0 RX, D1 TX | Parses UART commands, routes setpoints/stops and sends telemetry to the separate gateway. |
| Stirring subsystem | `controller/subsystems/stirring.h` / `.cpp` | D2 Hall sensor, D10 motor driver | RPM calculation, motor PI control and motor fault stops. |
| Temperature subsystem | `controller/subsystems/temperature.h` / `.cpp` | A3 thermistor, D4 heater driver | Thermistor conversion, heater hysteresis and sensor fault handling. |
| pH subsystem | `controller/subsystems/ph.h` / `.cpp` | A0 pH amplifier/divider, D7 base-pump driver, D8 acid-pump driver | pH sampling, calibration, timed dosing, mixing waits and latched faults. |
| Host checks | `controller/subsystems/test_subsystems.py` | Simulated IO only | Exercises the subsystems and interface using simulated Arduino IO and time. |

The headers expose the public functions. Implementation details and state live in an anonymous namespace inside each subsystem's namespace, so another module cannot accidentally change its target, counters or pins.

## The shared subsystem template

Each subsystem follows the same lifecycle:

| Function | Role |
| --- | --- |
| `begin()` | Configure pins, reset state and leave the actuator off. Called once in `setup()`. |
| `setTarget(value)` | Validate a target and enable control; return whether it was accepted. |
| `update()` | Read or act when that subsystem's next interval is due, then return promptly. |
| `stop()` | Turn its actuator off immediately and disable control. |
| Reading/state getters | Expose readings and commanded output states to the interface without serial IO in the subsystem. |

This is a shared function convention, **not C++ runtime polymorphism**. There is no base class, inheritance, virtual dispatch or array of generic subsystem objects. `Stirring::update()`, `Temperature::update()` and `PH::update()` are explicitly named calls. They play the same lifecycle role, while signatures and extra getters differ where the hardware needs them. Temperature and stirring return `bool` from `begin()` to report PWM setup success; pH returns `void`. If PWM setup fails, that actuator remains off.

`controller.ino` is deliberately small:

```cpp
void setup() {
  Stirring::begin();
  Temperature::begin();
  PH::begin();
  Interface::begin();
}

void loop() {
  Interface::readCommands();
  Stirring::update();
  Temperature::update();
  PH::update();
  Interface::report();
}
```

All three loops share one CPU. Each `update()` checks `millis()` or `micros()` rather than sleeping with `delay()`. A pH mixing wait therefore does not block heater control or motor feedback. Unsigned elapsed-time subtraction keeps the timers working across clock rollover. Hall edges are captured in an interrupt; ESP32 critical sections protect the timing state shared between the ISR and the main loop.

The sketch explicitly includes each subsystem `.cpp` because Arduino does not automatically compile this arbitrary subfolder. `interface.cpp` is at the sketch root and Arduino compiles it normally. Do not also compile a second copy of the included subsystem sources.

## Stirring

`Stirring::begin()` configures the Hall input with a pull-up, attaches a rising-edge interrupt and leaves motor PWM at zero. `setTarget()` accepts 250–1000 RPM; zero stops the motor. An invalid direct call to `Stirring::setTarget()` stops it, while the UART interface rejects an invalid command before calling it, preserving the previous target.

The Hall calculation assumes **70 rising edges per output-shaft revolution**. The ISR records pulse periods and faults for persistent implausibly fast edges or a gap in an established signal. Every 10 ms, `update()` smooths frequency and converts it to RPM. A PI controller combines the speed error with the original dry-impeller feedforward calibration, limits PWM rise and ramps the startup reference. Stops include Hall loss after the startup grace period, overspeed and failure to make speed progress.

`getRpm()` returns measured speed; `getPwm()` returns the logical 0–1023 motor demand; `getStatus()` returns a stop reason or `nullptr` while controlling. The motor uses 7800 Hz, 10-bit LEDC PWM on D10 (channel 0). The retained tuning still needs verification with the actual driver and impeller load.

## Temperature

`Temperature::begin()` configures the thermistor input and heater PWM output, initially off. `setTarget()` accepts 25–35 °C and enables heating control. `update()` samples every 100 ms, calculates NTC resistance from the divider, then uses the beta equation to obtain Celsius.

The retained thermistor constants are 10 kΩ at 25 °C, a 10 kΩ fixed resistor and beta 4225 K. With ±0.5 °C hysteresis, the heater turns on below `target - 0.5`, off above `target + 0.5`, and retains its state inside that band. “On” is capped PWM, not continuous full power: the heater uses 20 kHz, 10-bit LEDC PWM on D4 (channel 2), capped at 639/1023 duty, nominally about 30 W only for the original 48 W heater at 12 V. Channel 2 uses a different timer from motor channel 0, preventing their different frequencies from interfering.

An ADC rail reading or nonfinite conversion reports `NAN` and switches heat off. This temperature fault is not latched: a later valid reading can resume heat if control is still enabled. `stop()` disables heating until another valid target. `getTemperature()` and `isHeating()` provide telemetry. Rail detection does not detect every possible thermistor/wiring fault.

## pH

`PH::begin()` leaves both pumps off and resets its sampling, fault and dose-budget state. `setTarget()` accepts pH 6–8. Every 20 ms, the sampler takes one ADC reading; after 40 samples it discards the highest and lowest, averages the other 38, applies calibration and smooths the result. One fresh batch therefore takes about 800 ms when the loop runs frequently.

The retained calibration is `pH = 3.79 × sensor_output_volts - 0.14`. The input circuit divides the sensor module's output by 1.5; the conversion compensates for that divider. These coefficients must be checked against buffer solutions and the actual module.

Below `target - 0.1`, control selects the base pump; above `target + 0.1`, it selects the acid pump. Only one pump may run. A dose lasts 1000 ms, followed by 180 seconds of mixing with both pumps off. Interrupting a dose with `stop()` still requires that mixing wait before a subsequent dose.

Sensor rails, invalid calculated pH, five seconds continuously outside pH 6–8, or attempting to exceed 20 doses on either pump latch control off. A valid target or `stop()` cannot clear a latched fault or reset dose budgets. `PH::begin()` or reboot resets them; investigate the cause before doing so. The 6–8 band is a firmware limit, not an experimentally established safe range for the reactor.

`getPH()` returns the smoothed reading or `NAN`; `isBasePumpOn()` / `isAcidPumpOn()` expose commanded pump state. `getStatus()` returns a stop/fault reason or `nullptr` while controlling. pH faults do not automatically stop the other subsystems.

## Command routing and reporting

The interface reads bounded amounts of UART input each loop, validates complete newline-terminated commands, and dispatches to the relevant `setTarget()`. `stop` calls all three `stop()` methods. Outputs remain off at boot until commanded; temperature and pH sensing still run while their control is stopped.

Once per second it sends seven CSV fields: `temp_c,ph,rpm,heater_on,motor_pwm,base_on,acid_on`. Missing sensor readings use `nan`; states are commanded outputs, not measurements of power or flow. Replies are `# ok` and `# rejected`. The link uses `Serial1` on D0 RX / D1 TX; native USB serial is separate and is not the command interface. Exact commands and delivery behavior are in the [protocol reference](MQTT_REFERENCE.md).

The networker converts this UART telemetry to MQTT JSON. The backend maps sensor JSON into a separate dashboard WebSocket schema. Dashboard setpoints are currently frontend simulations, and gateway connectivity does not establish controller or actuator health.

## Adding or changing a subsystem

1. Put its public lifecycle functions and getters in `subsystems/name.h`, and private pins/state/control in `subsystems/name.cpp` inside its own namespace.
2. Choose unused pins from the [shared wiring map](controller-wiring.md), including any required interrupt/PWM capability. Avoid changing timers used by other modules or Arduino timekeeping.
3. Include the `.cpp` once in `controller.ino`; add `begin()` in `setup()` and `update()` in `loop()`.
4. Add command routing, global-stop handling and telemetry integration in `interface.cpp` where needed. A telemetry schema change must also reach the gateway and canonical protocol reference.
5. Extend the host checks for changed behavior, compile for the Nano ESP32, and update the wiring guide. Keep initialization off, input validation and nonblocking timing.

This keeps the existing convention without introducing a generic subsystem framework.

## Validation and limits

Run `python3 controller/subsystems/test_subsystems.py` and `make controller` from the repository root. Host tests cover timing/rollover, sensor faults, heater hysteresis, Hall feedback/faults, pump timing/budgets, command parsing and stopping. They simulate IO; board compilation separately checks the installed ESP32 core. The host checks exercise both core 2.x and 3.x LEDC API branches.

There is no independent shutdown if the program hangs, and loss of gateway communication does not automatically stop an already enabled subsystem. Physical sensor calibration, pump flow, loaded motor tuning and driver compatibility require bench verification. Do not upload or operate hardware as part of software-only validation.
