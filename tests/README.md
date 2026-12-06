# Phase 1 Wokwi device tests

## Phase 3 configuration and Flash storage

Run desktop validation and safety update tests with:

```sh
python3 -m unittest discover -s tests/pc -v
```

Upload `firmware/config.py`, `firmware/thresholds.py`, `firmware/main.py` and
the dependent firmware package to Wokwi. Use `mpremote fs cp` to add or remove
`/config.json` and `/config.json.tmp`, then inspect the serial boot log and
filesystem. Scenarios:

1. First boot without `config.json`: expect defaults, `MISSING`,
   `provisioned=False`, and the log saying it would enter AP mode in Phase 4.
2. Upload a valid config with a lower `temp_warn`: expect that value in the
   redacted boot log and WARNING at the lower threshold.
3. Upload malformed JSON: expect defaults, `CORRUPT`, a backup at
   `/config.json.bad`, and continued operation.
4. Upload valid JSON with invalid fields: expect per-key defaults and
   `INVALID_FIELDS`; no password is printed.
5. Call `config.save(valid_config)`, soft reset, and confirm values persist.
6. Remove `config.json`, leave a valid `config.json.tmp`, then soft reset;
   expect recovery into `config.json` with status `OK`.
7. Ctrl-click (Cmd-click on Mac) the Wokwi Test button to latch it pressed,
   then reset the ESP32. The sticky press remains active across the reset; after
   boot, expect the OLED reset message, removal report, and
   default/unprovisioned boot state. Ctrl-click again to release it.

Persistence observation during Phase 3: uploaded files and directories were
still present after `mpremote` caused a soft reset. A fresh Wokwi simulator
session started with only `boot.py`, so its filesystem does not persist across
a full session restart. The `config.save()` path itself has not yet been
exercised on-device; run scenario 5 to verify its write and rename behavior.

Wokwi execution record (2026-12-06): all seven functional scenarios passed in
the VS Code simulator. First boot reported `MISSING` and unprovisioned; the
valid config reported `OK` and provisioned; malformed JSON reported `CORRUPT`
and `/config.json.bad` was confirmed in the filesystem; an invalid temperature
threshold reported `INVALID_FIELDS`, kept the valid SSID, and fell back to
60 °C. `config.save()` persisted a new 42 °C warning threshold over an existing
config through reboot, and a 53.2 °C sample triggered WARNING. A valid leftover
temp file recovered with status `OK` and a 43 °C warning threshold. Ctrl-click
latched the GPIO 4 button across reset; factory reset removed
`/config.json` and `/config.json.bad`, then booted with `MISSING` and
`provisioned=False`.

During manual filesystem inspection, interrupting the running safety loop from
the REPL stopped watchdog feeding and caused the expected watchdog reboot. Do
not use the REPL while measuring normal runtime; upload a test file or use
`mpremote run` to perform short checks and reboot promptly.

`config.save()` successfully replaced an existing file in Wokwi, but its
fallback initially hid whether `os.rename()` replaced the target directly.
The direct Wokwi probe then reported `DIRECT_RENAME=REPLACED` and
`RENAME_TARGET_CONTENTS=new`; the fallback was not needed on this simulator
filesystem. The probe is available at:

```sh
mpremote connect port:rfc2217://localhost:4000 run tests/wokwi/phase3_rename_probe.py
```

The probe prints `DIRECT_RENAME=REPLACED` or `DIRECT_RENAME=REJECTED` and, if
needed, confirms that remove-then-rename succeeds. The Wokwi CLI separately
reported exhausted monthly free CI minutes; the functional checks above ran in
the VS Code simulator.

## Phase 2 core multitasking and safety

Start the normal Wokwi project. `firmware/main.py` starts sensors, local safety
and OLED tasks; there is no Wi-Fi, MQTT, portal or persistent configuration in
this phase. Default limits are 60/80 °C and 5/15 cm deviation from the
five-reading startup distance baseline. Two consecutive critical samples reject
single spikes and add up to one sensor period (about 200 ms for temperature,
50 ms for distance), plus sensor-read time. A distance timeout is bounded at
30 ms. On startup, the task waits 100 ms, discards one echo, then calibrates;
this takes up to about 330 ms including five timeout samples.

| Scenario | What to do | OLED / RGB / buzzer / servo / serial expected |
|---|---|---|
| Temperature warning then critical | Raise BME280 above 60 °C, then above 80 °C and hold for two acquisitions. | WARNING shows state and measurements; RGB orange, buzzer intermittent, servo operating. CRITICAL OLED shows fault/value and `RESET BTN`; RGB red, continuous buzzer, servo safe. Serial logs fault and reaction time in microseconds. |
| Displacement warning then critical | Move HC-SR04 slider more than 5 cm then more than 15 cm from startup baseline. | Same WARNING then CRITICAL output behavior; OLED critical fault is `DISPLACEMENT`. |
| Critical latch | After CRITICAL, return both measurements to normal. | CRITICAL remains on OLED; red, continuous buzzer and safe servo remain. |
| Reset while high, then low | Press button B/GPIO 4 while any value remains at/above warning, then lower all readings below warning minus hysteresis and press again. | First press logs `RESET False` with reason and remains critical. Second logs accepted and returns to normal: green, buzzer off, servo operating. |
| Sensor failure | If Wokwi permits it, disconnect or force invalid sensor reads; otherwise this needs a driver fault injection on hardware. | Three consecutive failures warn with `SENSOR_FAIL`; ten failures latch critical and activate safe outputs. Serial reports the transition/reaction time. |

Run desktop state-machine tests with `python3 -m unittest discover -s tests/pc -v`.
The automated Wokwi thermal, displacement, refusal, and reset sequence is
`tests/wokwi/phase2_safety.yaml`. It intentionally leaves 240 seconds at the
start for uploading `firmware/` over RFC2217 and launching `firmware/main.py`.
It captures the critical OLED screen at `tests/wokwi/phase2-critical.png`.

These are standalone tests. Run one directly with `mpremote run`; it prints
`PASS` or `FAIL` in the terminal. They do not start the Phase 2 runtime or
safety state machine.

Compile the BME280 custom chip once after changing its C implementation:

```sh
/home/hakim/.wokwi/bin/wokwi-cli chip compile chips/bme280.chip.c -o chips/bme280.chip.wasm
```

Start the project with the Wokwi VS Code extension or the CLI (which requires a
Wokwi CLI token):

```sh
/home/hakim/.wokwi/bin/wokwi-cli . --timeout 30000
```

## Upload the firmware drivers

Start the Wokwi simulation first. From the repository root, copy the Python
package files needed by the tests. Do not recursively copy `firmware/`, because
it also contains the large MicroPython firmware `.bin` image:

```sh
mpremote connect port:rfc2217://localhost:4000 fs mkdir :firmware
mpremote connect port:rfc2217://localhost:4000 fs mkdir :firmware/drivers
mpremote connect port:rfc2217://localhost:4000 fs cp firmware/__init__.py firmware/pins.py firmware/displacement.py :firmware/
mpremote connect port:rfc2217://localhost:4000 fs cp firmware/drivers/__init__.py firmware/drivers/bme280.py firmware/drivers/hcsr04.py firmware/drivers/ssd1306.py firmware/drivers/servo.py firmware/drivers/buzzer.py firmware/drivers/rgb.py firmware/drivers/button.py :firmware/drivers/
```

The simulator's filesystem is reset when its window closes, so repeat this
copy after restarting Wokwi. The custom BME280 chip is compiled and registered
through the root `wokwi.toml` file.

## Run one test at a time

Run one test file at a time from the repository root. Test output appears in
the terminal. For button and displacement tests, interact with the Wokwi part
while the command is running.

```sh
mpremote connect port:rfc2217://localhost:4000 run tests/test_bme280.py
```

Use the same command with the test filename from this table:

| Device | Test script | What PASS means |
|---|---|---|
| BME280 | `tests/test_bme280.py` | I2C scan finds `0x76`, ID is `0x60`, and compensated values are in range. Defaults should be about 25 °C, 50% RH, 101325 Pa. |
| HC-SR04 | `tests/test_hcsr04.py` | A distance and five-sample median are returned; no sample exceeds the 30 ms echo timeout. Default slider is 100 cm. |
| SSD1306 | `tests/test_oled.py` | I2C scan finds `0x3C`; text and a test fault message appear on the 128×64 display. |
| Servo | `tests/test_servo.py` | PWM steps through 0°, 45°, 90°, 135°, 180°, `OPERATING`, and `SAFE`. Watch the horn move. |
| Buzzer | `tests/test_buzzer.py` | A tone sounds for 300 ms, then stops; serial prints PASS. |
| RGB LED | `tests/test_rgb.py` | The common-cathode LED shows green, orange, red, then off. |
| Button | `tests/test_button.py` | It reports press and release after debouncing. Click while prompted, then click again to release. |
| Displacement | `tests/test_displacement.py` | It calibrates five baseline samples and reports deviation and rate after the distance changes. |

The scripts expect drivers at `/firmware`. Rerun any script by issuing its
`mpremote run` command again; no reset or copy-to-main step is needed.

## Change sensor values while testing

- **BME280:** click the custom BME280 chip in the diagram. Its controls set
  temperature, humidity, and pressure. Defaults are 25.0 °C, 50.0% RH, and
  101325 Pa. After changing a slider, rerun `test_bme280.py`; it prints the
  compensated value so you can see the change. The script checks physical
  ranges, allowing non-default slider values.
- **HC-SR04:** click the sensor and move its `distance` slider (2–400 cm).
  `test_hcsr04.py` prints both the current distance and median. The diagram
  starts at 100 cm. For `test_displacement.py`, start at 100 cm so its five
  calibration samples establish the baseline, then move the slider by about
  8 cm during the five-second prompt.

