"""Standalone HC-SR04 distance and timeout test."""
from firmware.pins import HCSR04_TRIG, HCSR04_ECHO
from firmware.drivers.hcsr04 import HCSR04

try:
    sensor = HCSR04(HCSR04_TRIG, HCSR04_ECHO)
    distance = sensor.distance_cm()
    print("HC-SR04 distance:", distance, "cm")
    if distance is None:
        raise RuntimeError("no echo before the 30 ms timeout")
    median = sensor.median_cm(5)
    print("HC-SR04 median of 5:", median, "cm")
    if median is None:
        raise RuntimeError("one or more median samples timed out")
    if not 2.0 <= distance <= 400.0:
        raise RuntimeError("distance is outside the Wokwi sensor range")
    print("PASS: distance and median readings")
except Exception as exc:
    print("FAIL: HC-SR04:", exc)
