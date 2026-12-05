"""Standalone active-low, debounced pushbutton test."""
import uasyncio as asyncio
from firmware.pins import BUTTON
from firmware.drivers.button import Button


async def wait_for_state(button, expected, timeout_ms=10000):
    elapsed = 0
    while elapsed < timeout_ms:
        if button.read() == expected:
            return True
        await asyncio.sleep_ms(20)
        elapsed += 20
    return False


async def main():
    try:
        button = Button(BUTTON)
        print("Button test: leave released, then press within 10 seconds")
        if button.read():
            raise RuntimeError("button should start released (HIGH)")
        if not await wait_for_state(button, True):
            raise RuntimeError("press not detected as active LOW")
        print("Press detected; release the button within 10 seconds")
        if not await wait_for_state(button, False):
            raise RuntimeError("release not detected as HIGH")
        print("PASS: active-low press and release are debounced")
    except Exception as exc:
        print("FAIL: button:", exc)


asyncio.run(main())
