"""Phase 3 boot and cooperative runtime; networking and portal are not started."""
import uasyncio as asyncio
from machine import I2C, Pin, WDT

try:
    from . import config, pins
    from .state import State
    from .thresholds import Thresholds
    from .tasks.sensors import task_sensors
    from .tasks.safety import task_safety, force_safe
    from .tasks.display import task_display
    from .drivers.ssd1306 import Screen
except ImportError:
    from firmware import config, pins
    from firmware.state import State
    from firmware.thresholds import Thresholds
    from firmware.tasks.sensors import task_sensors
    from firmware.tasks.safety import task_safety, force_safe
    from firmware.tasks.display import task_display
    from firmware.drivers.ssd1306 import Screen

USE_WATCHDOG = True
RESTART_DELAY_MS = 500
RESET_HOLD_MS = 3000


async def _factory_reset_if_held():
    """A continuous GPIO 4 hold for three seconds at boot requests reset."""
    button = Pin(pins.BUTTON, Pin.IN, Pin.PULL_UP)
    if button.value():
        return False
    elapsed = 0
    while elapsed < RESET_HOLD_MS:
        if button.value():
            return False
        await asyncio.sleep_ms(50)
        elapsed += 50
    removed = config.factory_reset()
    try:
        i2c = I2C(0, sda=Pin(pins.I2C_SDA), scl=Pin(pins.I2C_SCL), freq=400000)
        await Screen(i2c).show_lines(("FACTORY RESET", "Config removed", str(len(removed)) + " files"))
    except Exception as exc:
        print("OLED reset message unavailable:", exc)
    print("BOOT: factory reset removed", removed)
    return True


async def _restartable(name, function, state):
    while True:
        try:
            await function(state)
        except Exception as exc:
            print(name, "failed; restarting:", exc)
            await asyncio.sleep_ms(RESTART_DELAY_MS)


async def _safety_guard(state, watchdog, config_data):
    while True:
        try:
            await task_safety(state, watchdog, config_data)
        except Exception as exc:
            print("SAFETY TASK FAILED; forcing safe outputs:", exc)
            try:
                force_safe()
            except Exception as output_exc:
                print("SAFE OUTPUT ERROR:", output_exc)
            await asyncio.sleep_ms(RESTART_DELAY_MS)


async def main():
    await _factory_reset_if_held()
    cfg, status = config.load()
    print("BOOT: config status={}".format(status))
    print("BOOT: config={}".format(config.redacted(cfg)))
    provisioned = config.is_provisioned(cfg)
    print("BOOT: provisioned={} -> {}".format(
        provisioned, "station setup deferred" if provisioned else "would enter AP mode in Phase 4"))
    if status == "INVALID_FIELDS":
        for error in config.LAST_ERRORS:
            print("BOOT: config error:", error)
    state = State()
    state.config = cfg
    state.thresholds = Thresholds(cfg)
    watchdog = WDT(timeout=5000) if USE_WATCHDOG else None
    asyncio.create_task(_restartable("sensors", task_sensors, state))
    asyncio.create_task(_safety_guard(state, watchdog, cfg))
    asyncio.create_task(_restartable("display", task_display, state))
    while True:
        await asyncio.sleep_ms(1000)


asyncio.run(main())
