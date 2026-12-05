"""Standalone audible buzzer test."""
import uasyncio as asyncio
from firmware.pins import BUZZER
from firmware.drivers.buzzer import Buzzer


async def main():
    buzzer = None
    try:
        buzzer = Buzzer(BUZZER)
        print("Buzzer should sound for 300 ms")
        await buzzer.beep(300)
        print("PASS: cooperative 300 ms beep completed")
    except Exception as exc:
        print("FAIL: buzzer:", exc)
    finally:
        if buzzer is not None:
            buzzer.off()
            buzzer.deinit()


asyncio.run(main())
