"""Phase 2 cooperative runtime. No configuration or networking is started."""
import uasyncio as asyncio
from machine import WDT

try:
    from .state import State
    from .tasks.sensors import task_sensors
    from .tasks.safety import task_safety, force_safe
    from .tasks.display import task_display
except ImportError:
    # Also supports copying this file to the ESP32 root as ``main.py``.
    from firmware.state import State
    from firmware.tasks.sensors import task_sensors
    from firmware.tasks.safety import task_safety, force_safe
    from firmware.tasks.display import task_display

USE_WATCHDOG = True  # Wokwi probe confirmed machine.WDT support.
RESTART_DELAY_MS = 500


async def _restartable(name, function, state):
    while True:
        try:
            await function(state)
        except Exception as exc:
            print(name, "failed; restarting:", exc)
            await asyncio.sleep_ms(RESTART_DELAY_MS)


async def _safety_guard(state, watchdog):
    while True:
        try:
            await task_safety(state, watchdog)
        except Exception as exc:
            print("SAFETY TASK FAILED; forcing safe outputs:", exc)
            try:
                force_safe()
            except Exception as output_exc:
                print("SAFE OUTPUT ERROR:", output_exc)
            await asyncio.sleep_ms(RESTART_DELAY_MS)


async def main():
    state = State()
    watchdog = WDT(timeout=5000) if USE_WATCHDOG else None
    asyncio.create_task(_restartable("sensors", task_sensors, state))
    asyncio.create_task(_safety_guard(state, watchdog))
    asyncio.create_task(_restartable("display", task_display, state))
    while True:
        await asyncio.sleep_ms(1000)


asyncio.run(main())
