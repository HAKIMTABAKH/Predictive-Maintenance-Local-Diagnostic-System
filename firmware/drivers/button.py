"""Non-blocking, stateful debouncer for an active-low pushbutton."""

from machine import Pin
from time import ticks_diff, ticks_ms


class Button:
    """Debounce a pull-up button; call ``read`` regularly to sample it."""

    def __init__(self, pin, debounce_ms=30):
        self.pin = Pin(pin, Pin.IN, Pin.PULL_UP)
        self.debounce_ms = debounce_ms
        self._raw = self.pin.value()
        self._stable = self._raw
        self._changed_at = ticks_ms()

    def read(self):
        """Return stable active-low state; does not wait or sleep."""
        now = ticks_ms()
        raw = self.pin.value()
        if raw != self._raw:
            self._raw = raw
            self._changed_at = now
        elif raw != self._stable and ticks_diff(now, self._changed_at) >= self.debounce_ms:
            self._stable = raw
        return self._stable == 0

    def is_pressed(self):
        """Return whether the debounced state is pressed."""
        return self.read()
