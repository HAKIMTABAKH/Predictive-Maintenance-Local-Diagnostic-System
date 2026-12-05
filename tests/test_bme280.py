"""Standalone test for the custom BME280 at 0x76."""
import uasyncio as asyncio
from machine import I2C, Pin
from firmware.drivers.bme280 import BME280


async def main():
    try:
        i2c = I2C(0, sda=Pin(21), scl=Pin(22), freq=100000)
        if 0x76 not in i2c.scan():
            raise RuntimeError("address 0x76 not found")
        if i2c.readfrom_mem(0x76, 0xD0, 1)[0] != 0x60:
            raise RuntimeError("chip ID is not 0x60")
        sensor = BME280(i2c)
        temperature, pressure, humidity = await sensor.read()
        print("BME280: %.2f C, %.1f Pa, %.2f %%RH" %
              (temperature, pressure, humidity))
        if not (-40.0 <= temperature <= 85.0):
            raise RuntimeError("temperature is outside the BME280 range")
        if not (0.0 <= humidity <= 100.0):
            raise RuntimeError("humidity is outside the BME280 range")
        if not (30000.0 <= pressure <= 110000.0):
            raise RuntimeError("pressure is outside the BME280 range")
        if (abs(temperature - 25.0) <= 0.2 and abs(humidity - 50.0) <= 2.0
                and abs(pressure - 101325.0) <= 150.0):
            print("PASS: default environment matches 25 C, 50% RH, 101325 Pa")
        else:
            print("INFO: readings differ from defaults; check the chip controls if unexpected")
        print("PASS: BME280 detection, ID, and compensated readings")
    except Exception as exc:
        print("FAIL: BME280:", exc)


asyncio.run(main())
