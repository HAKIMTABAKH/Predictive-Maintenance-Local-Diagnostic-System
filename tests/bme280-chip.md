# Custom BME280 chip implementation

The chip is implemented in `chips/bme280.chip.c`, described by
`chips/bme280.chip.json`, compiled to `chips/bme280.chip.wasm`, and registered
in the root `wokwi.toml`. `tests/test_bme280.py` uses the vendored MicroPython
driver in `firmware/drivers/bme280.py`.

Compile the chip from the repository root with the official Wokwi CLI:

```sh
/home/hakim/.wokwi/bin/wokwi-cli chip compile chips/bme280.chip.c -o chips/bme280.chip.wasm
```

For native callback and compensation regression checks:

```sh
cc -std=c11 -Wno-attributes -Wno-unused-function tests/bme280_chip_native_test.c -lm -o /tmp/bme280-chip-test
/tmp/bme280-chip-test
```

See `tests/README.md` for uploading drivers, starting the simulator, running
the MicroPython test, and changing the BME280 controls.
