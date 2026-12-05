# Phase 1 hardware and wiring

## Pin map

| Signal | ESP32 GPIO |
|---|---:|
| I2C SDA | 21 |
| I2C SCL | 22 |
| HC-SR04 TRIG | 5 |
| HC-SR04 ECHO | 18 |
| Servo PWM | 13 |
| Buzzer positive | 25 |
| RGB red | 26 |
| RGB green | 27 |
| RGB blue | 14 |
| Pushbutton | 4 (internal pull-up, active low) |

The values live in `firmware/pins.py` and are the only GPIO definitions used by
the MicroPython drivers and tests.

## Wiring table

| Wokwi part | Pin | ESP32 / connection | Notes |
|---|---|---|---|
| Custom BME280 | VCC, GND | 3V3, GND | I2C address `0x76`; SDA GPIO 21, SCL GPIO 22. |
| `board-ssd1306` | VCC, GND | 5V, GND | 128×64 I2C OLED, address `0x3C`; shares SDA/SCL with BME280. |
| `wokwi-hc-sr04` | VCC, GND | 5V, GND | `distance` slider starts at 100 cm. TRIG GPIO 5, ECHO GPIO 18. |
| `wokwi-servo` | V+, GND, PWM | 5V, GND, GPIO 13 | PWM is 50 Hz; configured positions are 0° operating and 90° safe. |
| `wokwi-buzzer` | 1 (negative), 2 (positive) | GND, GPIO 25 | 2 kHz PWM tone in the driver. |
| `wokwi-rgb-led` | R, G, B | GPIO 26/27/14, each through 220 Ω | `common` is `cathode`; COM goes to GND. |
| `wokwi-pushbutton` | 1.l, 2.l | GPIO 4, GND | Pull-up configured in software; pressed reads LOW. |

All grounds are common. On real hardware, the HC-SR04 ECHO output is 5 V and
must pass through a 5 V-to-3.3 V voltage divider before reaching ESP32 GPIO 18.

## Displacement definition

At startup, `firmware/displacement.py` uses the median of five valid HC-SR04
samples as the stationary baseline. Deviation is the absolute distance from
that baseline in centimeters. Rate is the absolute change between consecutive
readings divided by elapsed seconds. Default deviation thresholds are 5 cm
(warning) and 15 cm (critical); the critical value follows the Phase 0 MQTT
contract, while the 5 cm warning is a provisional commissioning assumption.
Later configuration can replace these constants.
