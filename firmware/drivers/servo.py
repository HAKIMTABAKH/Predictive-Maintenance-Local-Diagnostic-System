"""50 Hz hobby-servo PWM wrapper."""

from machine import Pin, PWM

OPERATING = 0
SAFE = 90


class Servo:
    """Control a servo from 0 to 180 degrees using 50 Hz PWM."""

    OPERATING = OPERATING
    SAFE = SAFE

    def __init__(self, pin, operating=OPERATING, safe=SAFE,
                 min_us=500, max_us=2500):
        self.pwm = PWM(Pin(pin), freq=50)
        self.OPERATING = operating
        self.SAFE = safe
        self.min_us = min_us
        self.max_us = max_us

    def set_angle(self, deg):
        """Set angle (0–180°); pulse width defaults to 500–2500 us."""
        if not 0 <= deg <= 180:
            raise ValueError("servo angle must be between 0 and 180 degrees")
        pulse_us = self.min_us + (self.max_us - self.min_us) * deg / 180
        self.pwm.duty_u16(int(pulse_us * 65535 / 20000))

    def deinit(self):
        """Release the PWM peripheral."""
        self.pwm.deinit()
