# Phase 2 task architecture

The safety path is local. `task_sensors` updates the shared snapshot and wakes
`task_safety`; safety applies servo, buzzer and RGB outputs synchronously before
publishing the state change to the OLED task. Network tasks are not part of this
phase. A 5-second `machine.WDT` is enabled and fed only by the safety loop.

| Task | Period | Priority intent | Reads | Writes | Worst-case blocking time |
|---|---|---|---|---|---|
| `task_safety` | On each sample; button polled at most every 20 ms | Highest; local fault response | Sample snapshot, GPIO 4 | Servo, buzzer, RGB, safety/fault/reaction state, `state_changed` | Synchronous PWM/GPIO calls only; no intentional wait between detection and actuation |
| `task_sensors` | HC-SR04 ~50 ms; BME280 ~200 ms | Fast acquisition, below safety | BME280 I2C, HC-SR04 | Telemetry fields, failure counters, acquisition timestamp, `new_sample` | HC-SR04 up to 30 ms timeout; BME conversion yields 12 ms, short synchronous I2C calls. Startup baseline: 100 ms settle + discarded pulse + up to 5 × 30 ms |
| `task_display` | 250 ms (~4 Hz) | Lowest; presentation only | Shared state | SSD1306 framebuffer | Display refresh is chunked into 32-byte writes and yields between chunks; a single I2C write is bounded by hardware bus transaction time |

## Phase 2 assumptions

Pins follow `firmware/pins.py`. Startup waits 100 ms, discards one HC-SR04
reading, then takes a median of five to establish the stationary distance
baseline. Displacement is absolute deviation from baseline;
rate above 100 cm/s also raises WARNING. Defaults are temperature warning/critical
60/80 °C and displacement warning/critical 5/15 cm. Critical measurements need
two consecutive samples, adding about 200 ms for temperature or 50 ms for
distance before the second sample, plus driver timing. Sensor read failures warn
at 3 and latch critical at 10 consecutive failures. Startup calibration takes
up to about 330 ms including stabilization and echo timeouts. Warning clears only after
three samples below each warning threshold minus its hysteresis margin.
