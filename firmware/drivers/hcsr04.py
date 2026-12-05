"""HC-SR04 distance driver. A read blocks for at most the configured timeout."""

from machine import Pin, time_pulse_us
from time import sleep_us


class HCSR04:
    """Read distance in centimeters with a bounded echo timeout.

    ``timeout_us`` defaults to 30,000 us (about 5.1 m maximum acoustic round
    trip). ``distance_cm`` blocks for no longer than this timeout plus a 10 us
    trigger pulse. It returns ``None`` when no valid echo pulse is received.
    """

    def __init__(self, trig_pin, echo_pin, timeout_us=30000):
        self.trig = Pin(trig_pin, Pin.OUT, value=0)
        self.echo = Pin(echo_pin, Pin.IN)
        self.timeout_us = timeout_us

    def distance_cm(self):
        """Return one distance reading, or ``None`` after at most 30 ms timeout."""
        self.trig.value(0)
        sleep_us(2)
        self.trig.value(1)
        sleep_us(10)
        self.trig.value(0)
        try:
            pulse = time_pulse_us(self.echo, 1, self.timeout_us)
        except OSError:
            return None
        if pulse <= 0 or pulse >= self.timeout_us:
            return None
        return pulse / 58.0

    def median_cm(self, count=5):
        """Return median of valid samples; each sample has the timeout above."""
        if count < 1:
            raise ValueError("count must be at least 1")
        values = []
        for _ in range(count):
            value = self.distance_cm()
            if value is not None:
                values.append(value)
        if len(values) != count:
            return None
        values.sort()
        return values[len(values) // 2]
