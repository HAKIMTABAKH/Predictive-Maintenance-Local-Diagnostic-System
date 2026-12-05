"""Standalone servo endpoint and named-position test."""
import uasyncio as asyncio
from firmware.pins import SERVO
from firmware.drivers.servo import Servo


async def main():
    servo = None
    try:
        servo = Servo(SERVO)
        for angle in (0, 45, 90, 135, 180, servo.OPERATING, servo.SAFE):
            servo.set_angle(angle)
            print("Servo angle:", angle)
            await asyncio.sleep_ms(500)
        print("PASS: servo accepted 0-180 degrees and named positions")
    except Exception as exc:
        print("FAIL: servo:", exc)
    finally:
        if servo is not None:
            servo.deinit()


asyncio.run(main())
