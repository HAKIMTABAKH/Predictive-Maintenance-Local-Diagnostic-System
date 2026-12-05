# Phase 1 Wokwi device tests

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

