"""Piezo buzzer driver with a cooperative, non-blocking beep helper."""

import uasyncio as asyncio
from machine import Pin, PWM


class Buzzer:
    """Generate a 2 kHz tone; ``beep`` yields to the uasyncio event loop."""

    def __init__(self, pin, frequency=2000):
        self.pwm = PWM(Pin(pin), freq=frequency)
        self.off()

    def on(self):
        """Start a continuous tone."""
        self.pwm.duty_u16(32768)

    def off(self):
        """Stop the tone without deinitializing PWM."""
        self.pwm.duty_u16(0)

    async def beep(self, ms):
        """Sound for ``ms`` milliseconds without blocking other async tasks."""
        if ms < 0:
            raise ValueError("beep duration must be non-negative")
        self.on()
        try:
            await asyncio.sleep_ms(ms)
        finally:
            self.off()

    def deinit(self):
        """Release the PWM peripheral."""
        self.pwm.deinit()
