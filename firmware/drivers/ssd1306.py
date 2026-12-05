"""Cooperative SSD1306 I2C driver and small text-screen helper.

Based on MicroPython's ``drivers/display/ssd1306.py``.
Copyright (c) 2013-2026 Damien P. George and MicroPython contributors.
MIT License: permission is granted, free of charge, to use, copy, modify,
merge, publish, distribute, sublicense, and/or sell this software, provided
the copyright and permission notice are included. THE SOFTWARE IS PROVIDED
"AS IS", WITHOUT WARRANTY OF ANY KIND.

Copyright (c) 2013-2026 Damien P. George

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
"""

import uasyncio as asyncio
import framebuf


class SSD1306_I2C:
    """128x64 SSD1306 I2C framebuffer with cooperative chunked refresh."""

    def __init__(self, width, height, i2c, address=0x3C):
        if width != 128 or height != 64:
            raise ValueError("this project uses a 128x64 SSD1306")
        self.width = width
        self.height = height
        self.i2c = i2c
        self.address = address
        self.buffer = bytearray(width * height // 8)
        self.fb = framebuf.FrameBuffer(self.buffer, width, height, framebuf.MONO_VLSB)
        self._init_display()

    def _command(self, value):
        self.i2c.writeto(self.address, bytes((0x00, value)))

    def _init_display(self):
        for command in (0xAE, 0x20, 0x00, 0x40, 0xA1, 0xA8, 0x3F, 0xC8,
                        0xD3, 0x00, 0xDA, 0x12, 0xD5, 0x80, 0xD9, 0xF1,
                        0xDB, 0x30, 0x81, 0xCF, 0xA4, 0xA6, 0x8D, 0x14, 0xAF):
            self._command(command)

    async def show_async(self):
        """Refresh all 1024 bytes in 32-byte I2C writes, yielding between writes."""
        for command in (0x21, 0, self.width - 1, 0x22, 0, 7):
            self._command(command)
        for start in range(0, len(self.buffer), 32):
            chunk = self.buffer[start:start + 32]
            self.i2c.writeto(self.address, b"\x40" + chunk)
            await asyncio.sleep_ms(0)


class Screen:
    """Convenience text methods used by the later display task."""

    def __init__(self, i2c, address=0x3C):
        self.display = SSD1306_I2C(128, 64, i2c, address)

    async def show_lines(self, lines):
        """Clear and display up to eight 21-character text lines."""
        self.display.fb.fill(0)
        for index, line in enumerate(lines[:8]):
            self.display.fb.text(str(line)[:21], 0, index * 8)
        await self.display.show_async()

    async def show_fault(self, text):
        """Display a prominent fault label and its short description."""
        self.display.fb.fill(0)
        self.display.fb.text("FAULT", 0, 0)
        self.display.fb.text(str(text)[:21], 0, 16)
        await self.display.show_async()
