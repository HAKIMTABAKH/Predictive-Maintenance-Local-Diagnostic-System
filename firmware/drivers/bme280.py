"""Cooperative float BME280 driver, adapted from robert-hh/BME280.

Upstream: https://github.com/robert-hh/BME280 (bme280_float.py)
Copyright (c) 2016 Paul Cunnane and Peter Dahlebrg; portions based on the
Adafruit BME280 Python library, Copyright (c) 2014 Adafruit Industries.
MIT License: permission is granted, free of charge, to use, copy, modify,
merge, publish, distribute, sublicense, and/or sell this software, provided
the copyright and permission notice are included. THE SOFTWARE IS PROVIDED
"AS IS", WITHOUT WARRANTY OF ANY KIND.

Permission notice:
Copyright (c) 2014 Adafruit Industries
Copyright (c) 2016 Paul Cunnane and Peter Dahlebrg

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

This compact adaptation uses the upstream Bosch compensation equations but
performs a fixed cooperative conversion wait instead of calling time.sleep.
"""

import uasyncio as asyncio
from ustruct import unpack

BME280_I2CADDR = 0x76
OVERSAMPLE_X1 = 1
MODE_FORCED = 1
READ_WAIT_MS = 12


class BME280:
    """Read calibrated temperature (°C), pressure (Pa), and humidity (%).

    ``read`` is asynchronous and yields for at most 12 ms for the x1 conversion;
    I2C transactions are synchronous and short. I2C errors raise OSError with
    operation context. The tuple order is temperature, pressure, humidity.
    """

    def __init__(self, i2c, address=BME280_I2CADDR):
        self.i2c = i2c
        self.address = address
        self.temperature = None
        self.pressure = None
        self.humidity = None
        try:
            if self.i2c.readfrom_mem(address, 0xD0, 1)[0] != 0x60:
                raise OSError("unexpected chip ID")
            self._load_calibration()
            self.i2c.writeto_mem(address, 0xF2, b"\x01")
        except OSError as exc:
            raise OSError("BME280 initialization failed: {}".format(exc))

    def _load_calibration(self):
        """Read Bosch factory calibration registers."""
        a = self.i2c.readfrom_mem(self.address, 0x88, 26)
        h = self.i2c.readfrom_mem(self.address, 0xE1, 7)
        (self.t1, self.t2, self.t3, self.p1, self.p2, self.p3, self.p4,
         self.p5, self.p6, self.p7, self.p8, self.p9, _, self.h1) = unpack(
            "<HhhHhhhhhhhhBB", a)
        self.h2 = unpack("<h", h[0:2])[0]
        self.h3 = h[2]
        self.h4 = (h[3] if h[3] < 128 else h[3] - 256) * 16 + (h[4] & 0x0F)
        self.h5 = (h[5] if h[5] < 128 else h[5] - 256) * 16 + (h[4] >> 4)
        if self.h4 >= 2048:
            self.h4 -= 4096
        if self.h5 >= 2048:
            self.h5 -= 4096
        self.h6 = h[6] if h[6] < 128 else h[6] - 256
        if self.t1 == 0 or self.p1 == 0:
            raise OSError("invalid BME280 calibration coefficients")

    async def read(self):
        """Trigger one x1 forced conversion and return (°C, Pa, %RH).

        The conversion wait is cooperative and bounded at 12 ms. A failed I2C
        operation raises a contextual OSError rather than returning stale data.
        """
        try:
            self.i2c.writeto_mem(self.address, 0xF4, b"\x25")
            await asyncio.sleep_ms(READ_WAIT_MS)
            raw = self.i2c.readfrom_mem(self.address, 0xF7, 8)
        except OSError as exc:
            raise OSError("BME280 measurement read failed: {}".format(exc))
        adc_p = (raw[0] << 12) | (raw[1] << 4) | (raw[2] >> 4)
        adc_t = (raw[3] << 12) | (raw[4] << 4) | (raw[5] >> 4)
        adc_h = (raw[6] << 8) | raw[7]
        self.temperature, fine = self._compensate_temperature(adc_t)
        self.pressure = self._compensate_pressure(adc_p, fine)
        self.humidity = self._compensate_humidity(adc_h, fine)
        return self.temperature, self.pressure, self.humidity

    def _compensate_temperature(self, adc):
        v1 = (adc / 16384.0 - self.t1 / 1024.0) * self.t2
        v2 = (adc / 131072.0 - self.t1 / 8192.0) ** 2 * self.t3
        fine = v1 + v2
        return fine / 5120.0, fine

    def _compensate_pressure(self, adc, fine):
        v1 = fine / 2.0 - 64000.0
        v2 = v1 * v1 * self.p6 / 32768.0 + v1 * self.p5 * 2.0
        v2 = v2 / 4.0 + self.p4 * 65536.0
        v1 = (self.p3 * v1 * v1 / 524288.0 + self.p2 * v1) / 524288.0
        v1 = (1.0 + v1 / 32768.0) * self.p1
        if v1 == 0:
            raise OSError("invalid BME280 pressure calibration")
        pressure = (1048576.0 - adc - v2 / 4096.0) * 6250.0 / v1
        v1 = self.p9 * pressure * pressure / 2147483648.0
        v2 = pressure * self.p8 / 32768.0
        return pressure + (v1 + v2 + self.p7) / 16.0

    def _compensate_humidity(self, adc, fine):
        x = fine - 76800.0
        x = ((adc - (self.h4 * 64.0 + self.h5 / 16384.0 * x)) *
             (self.h2 / 65536.0 * (1.0 + self.h6 / 67108864.0 * x *
                                    (1.0 + self.h3 / 67108864.0 * x))))
        humidity = x * (1.0 - self.h1 * x / 524288.0)
        return max(0.0, min(100.0, humidity))
