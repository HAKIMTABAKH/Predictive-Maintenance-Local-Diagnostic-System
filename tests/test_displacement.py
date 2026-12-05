"""Standalone baseline deviation and rate-of-change test."""
import uasyncio as asyncio
from time import ticks_ms
from firmware.pins import HCSR04_TRIG, HCSR04_ECHO
from firmware.drivers.hcsr04 import HCSR04
from firmware.displacement import Displacement, DISPLACEMENT_WARN_CM, DISPLACEMENT_CRIT_CM


async def main():
    try:
        sensor = HCSR04(HCSR04_TRIG, HCSR04_ECHO)
        monitor = Displacement.calibrate(sensor, 5)
        print("Baseline:", monitor.baseline_cm, "cm")
        monitor.update(monitor.baseline_cm, ticks_ms())
        print("Change the HC-SR04 distance slider by about 8 cm within 5 seconds")
        await asyncio.sleep_ms(5000)
        # Use a median after the slider change too, so one echo outlier cannot
        # turn the displacement check into a false warning/critical result.
        distance = sensor.median_cm(5)
        deviation, rate = monitor.update(distance, ticks_ms())
        print("Deviation:", deviation, "cm; rate:", rate, "cm/s")
        if deviation < DISPLACEMENT_WARN_CM or deviation >= DISPLACEMENT_CRIT_CM:
            raise RuntimeError("adjust the slider for a deviation between {} and {} cm".format(
                DISPLACEMENT_WARN_CM, DISPLACEMENT_CRIT_CM))
        if rate is None or rate <= 0:
            raise RuntimeError("expected a nonzero rate after changing distance")
        print("PASS: calibrated deviation and rate-of-change")
    except Exception as exc:
        print("FAIL: displacement:", exc)


asyncio.run(main())
