"""Standalone SSD1306 text and fault rendering test."""
import uasyncio as asyncio
from machine import I2C, Pin
from firmware.pins import I2C_SDA, I2C_SCL
from firmware.drivers.ssd1306 import Screen


async def main():
    try:
        i2c = I2C(0, sda=Pin(I2C_SDA), scl=Pin(I2C_SCL), freq=100000)
        if 0x3C not in i2c.scan():
            raise RuntimeError("SSD1306 address 0x3C not found")
        screen = Screen(i2c)
        await screen.show_lines(["Projet 10", "OLED PASS", "128 x 64"])
        await asyncio.sleep_ms(1000)
        await screen.show_fault("TEST FAULT")
        print("PASS: OLED found at 0x3C; text and fault screens sent")
    except Exception as exc:
        print("FAIL: OLED:", exc)


asyncio.run(main())
