"""OLED task; rendering stays outside the synchronous safety path."""
import uasyncio as asyncio
from machine import I2C, Pin

from .. import pins
from ..drivers.ssd1306 import Screen


async def task_display(state):
    i2c = I2C(0, sda=Pin(pins.I2C_SDA), scl=Pin(pins.I2C_SCL), freq=400000)
    screen = Screen(i2c)
    last_lines = None
    while True:
        # Refresh immediately on safety transitions, but keep a 4 Hz sample refresh.
        try:
            await asyncio.wait_for_ms(state.state_changed.wait(), 250)
        except asyncio.TimeoutError:
            pass
        if state.state_changed.is_set():
            state.state_changed.clear()
        if state.safety_state == "CRITICAL":
            lines = ("FAULT: " + str(state.fault_type),
                     "Value: " + str(state.fault_value), "RESET BTN")
        else:
            lines = ("State: " + state.safety_state,
                     "Temp: {} C".format("--" if state.temp is None else round(state.temp, 1)),
                     "Dist: {} cm".format("--" if state.dist is None else round(state.dist, 1)),
                     "Dev: {} cm".format("--" if state.deviation is None else round(state.deviation, 1)))
        if lines != last_lines:
            await screen.show_lines(lines)
            last_lines = lines
