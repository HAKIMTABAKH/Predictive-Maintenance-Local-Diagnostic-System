"""Standalone RGB preset test."""
import uasyncio as asyncio
from firmware.pins import RGB_R, RGB_G, RGB_B
from firmware.drivers.rgb import RGB


async def main():
    led = None
    try:
        led = RGB(RGB_R, RGB_G, RGB_B)
        for color in ("green", "orange", "red", "off"):
            getattr(led, color)()
            print("RGB preset:", color)
            await asyncio.sleep_ms(700)
        print("PASS: all RGB presets applied")
    except Exception as exc:
        print("FAIL: RGB:", exc)
    finally:
        if led is not None:
            led.off()
            led.deinit()


asyncio.run(main())
