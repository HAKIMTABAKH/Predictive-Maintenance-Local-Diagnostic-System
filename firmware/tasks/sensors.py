"""Bounded-rate BME280 and HC-SR04 acquisition task."""
import uasyncio as asyncio
from machine import I2C, Pin
from time import ticks_diff, ticks_ms, ticks_us

from .. import pins
from ..displacement import Displacement
from ..drivers.bme280 import BME280
from ..drivers.hcsr04 import HCSR04

BME_PERIOD_MS = 200
DISTANCE_PERIOD_MS = 50
HC_TIMEOUT_US = 30000


async def task_sensors(state):
    """One HC-SR04 read per pass; worst-case blocking is 30 ms + 12 ms BME wait."""
    i2c = I2C(0, sda=Pin(pins.I2C_SDA), scl=Pin(pins.I2C_SCL), freq=400000)
    bme = BME280(i2c)
    sonar = HCSR04(pins.HCSR04_TRIG, pins.HCSR04_ECHO, HC_TIMEOUT_US)
    # Let the echo model settle, then discard its first startup pulse.
    await asyncio.sleep_ms(DISTANCE_PERIOD_MS * 2)
    sonar.distance_cm()
    await asyncio.sleep_ms(DISTANCE_PERIOD_MS)
    baseline = None
    while baseline is None:
        value = sonar.median_cm(5)
        if value is not None:
            baseline = value
        else:
            state.sensor_failures["distance"] += 1
            await asyncio.sleep_ms(DISTANCE_PERIOD_MS)
    print("HC-SR04 baseline: {:.1f} cm".format(baseline))
    displacement = Displacement(baseline)
    next_bme = ticks_ms()
    while True:
        loop_start = ticks_ms()
        try:
            distance = sonar.distance_cm()
            if distance is None:
                state.sensor_failures["distance"] += 1
            else:
                state.sensor_failures["distance"] = 0
                state.dist = distance
                state.deviation, state.rate = displacement.update(distance, ticks_ms())
                state.dist_seq += 1
        except Exception as exc:
            state.sensor_failures["distance"] += 1
            print("HC-SR04 read failed:", exc)

        if ticks_diff(ticks_ms(), next_bme) >= 0:
            try:
                temp, _pressure, humidity = await bme.read()
                state.temp, state.hum = temp, humidity
                state.sensor_failures["temperature"] = 0
                state.temp_seq += 1
            except Exception as exc:
                state.sensor_failures["temperature"] += 1
                print("BME280 read failed:", exc)
            next_bme = ticks_ms() + BME_PERIOD_MS

        state.sample_acquired_us = ticks_us()
        state.last_sample_ms = ticks_ms()
        state.new_sample.set()
        elapsed = ticks_ms() - loop_start
        await asyncio.sleep_ms(max(0, DISTANCE_PERIOD_MS - elapsed))
