# Wokwi MicroPython setup (ESP32)

This project follows the official [Wokwi MicroPython VS Code example](https://github.com/wokwi/wokwi-vscode-micropython/tree/main/esp32) and [Wokwi MicroPython VS Code guide](https://docs.wokwi.com/vscode/vscode-micropython). The simulator runs the prebuilt MicroPython image configured in `wokwi.toml`; local Python files must be transferred to the simulated board over the RFC2217 serial connection.

## Start the simulator

1. Install the Wokwi for VS Code extension and activate its license if prompted.
2. Open this repository in VS Code and open `diagram.json`.
3. Start it with the command palette: **Wokwi: Start Simulator**. Keep the simulator tab visible.
4. In a terminal at the repository root, wait a few seconds for MicroPython to boot, then copy and execute the heartbeat:

```sh
python3 -m mpremote connect port:rfc2217://localhost:4000 fs cp firmware/main.py :main.py
python3 -m mpremote connect port:rfc2217://localhost:4000 run firmware/main.py
```

The serial monitor should show `Projet10 boot OK` once per second. This environment uses `python3` (not `python`); check that `mpremote` is installed with `python3 -m mpremote --help`. The `run` command is useful for immediate execution. To run automatically after a simulator reboot, first copy the file to `:main.py`, then use a soft reset (Ctrl+D in the Wokwi REPL or `mpremote ... soft-reset`).

## Upload subsequent project files

For each local file, use its destination on the board's filesystem. Example:

```sh
python3 -m mpremote connect port:rfc2217://localhost:4000 fs cp firmware/main.py :main.py
```

The official example uses port 4000. Its ESP32 directory includes a prebuilt MicroPython firmware binary referenced by `wokwi.toml`. The binary must be present at the configured path for the simulator to start; see the repository setup note if it is not available in this checkout. Wokwi's simulated filesystem is temporary and files need to be uploaded again after stopping the simulator.
