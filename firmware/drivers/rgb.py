"""PWM driver for a common-cathode RGB LED with series resistors."""

from machine import Pin, PWM


class RGB:
    """Set red, green, and blue intensities from 0 to 255."""

    def __init__(self, red_pin, green_pin, blue_pin):
        self.channels = [PWM(Pin(pin), freq=1000) for pin in
                        (red_pin, green_pin, blue_pin)]
        self.off()

    def set_color(self, r, g, b):
        """Set color channels (0–255); common-cathode active-high polarity."""
        for value in (r, g, b):
            if not 0 <= value <= 255:
                raise ValueError("RGB channel values must be between 0 and 255")
        for pwm, value in zip(self.channels, (r, g, b)):
            pwm.duty_u16(value * 257)

    def green(self):
        """Show the green preset."""
        self.set_color(0, 255, 0)

    def orange(self):
        """Show the orange preset."""
        self.set_color(255, 96, 0)

    def red(self):
        """Show the red preset."""
        self.set_color(255, 0, 0)

    def off(self):
        """Turn all channels off."""
        self.set_color(0, 0, 0)

    def deinit(self):
        """Release all PWM peripherals."""
        for pwm in self.channels:
            pwm.deinit()
