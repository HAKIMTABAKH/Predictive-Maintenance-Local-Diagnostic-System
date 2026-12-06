# AGENTS.md: Projet 10, Predictive Maintenance & Local Diagnostic System

This file is the single source of truth for any AI agent (or human) working on this repository. Read it fully before changing code. Update the **Status** checklist as phases are completed.

## 1. Project summary

**Goal:** Supervise a simulated industrial machine by combining multi-sensor monitoring, local alerts and wireless configuration.

**Two deliverable parts:**
1. **Firmware** (MicroPython, ESP32) simulated in **Wokwi** through the VS Code extension.
2. **Java desktop app** (JavaFX) that displays telemetry, shows alerts, and sends commands to the device.

**Official requirements (from the project brief):**
- **Captive portal mode:** on first boot, or if Wi-Fi cannot be found, the ESP32 starts an access point serving a web page where the operator sets the Wi-Fi credentials and alert thresholds. Everything is saved in `config.json` in Flash.
- **Real-time monitoring with `uasyncio`:** concurrent tasks for high-frequency acquisition, OLED display, network communication and safety.
- **Critical fault handling:** on overheating or abnormal displacement, the system goes to a safe state immediately (servo/relay cut-off, visual and audible alarm) **before** any confirmation from the cloud server.
- **Expected deliverables:** multitasking software architecture, captive portal demo, real-time reaction test on a fault.

**Hardware (all simulated in Wokwi):** ESP32, BME280 (temperature), HC-SR04 (vibration/displacement), servo motor, buzzer, SSD1306 OLED, RGB LED.

## 2. Golden rules (non-negotiable)

1. **Safety is local and first.** The safety task never waits for the network, the server or the Java app. Network code must never be able to block or delay it.
2. **No blocking calls** in firmware. Use `await asyncio.sleep_ms(...)`, never `time.sleep`.
3. **Critical state is latched.** Once `CRITICAL`, it stays until an explicit operator reset (physical button or `reset` command). It does not clear itself when values return to normal.
4. **Fail safe on bad data.** A sensor read failure or a corrupted `config.json` must fall back to safe defaults, never crash the main loop.
5. **Config is validated** before being written to Flash (type and range checks).
6. **Java: UI and communication are separated.** MQTT code lives in its own class and never touches JavaFX nodes directly.
7. Do not commit credentials. Use placeholders for Wi-Fi/MQTT secrets in examples.

## 3. Tech stack

| Part | Choice |
|---|---|
| Firmware | MicroPython for ESP32, `uasyncio` (`asyncio`), `umqtt.simple` or `umqtt.robust` (async-friendly wrapper if needed) |
| Simulation | Wokwi for VS Code (`wokwi.toml`, `diagram.json`) |
| Transport | MQTT over a public broker (HiveMQ or Mosquitto test) |
| Java app | Java 17+, JavaFX, Eclipse Paho MQTT client, Maven or Gradle |
| Data (optional) | CSV or SQLite logging on the Java side |

> **Open decision:** Wokwi plan (free or Club). The free tier cannot reach `localhost` on the PC (no private gateway), so the public MQTT broker is the default. Revisit if a paid plan is available.

## 4. Architecture

```
ESP32 (MicroPython, uasyncio)
 ├─ task_sensors   fast acquisition: BME280 + HC-SR04 → shared state
 ├─ task_safety    highest priority: thresholds → servo / buzzer / RGB / OLED fault
 ├─ task_display   OLED refresh
 ├─ task_network   MQTT: publish telemetry + alerts, receive commands
 └─ task_portal    only in AP mode: HTTP (+ DNS catch-all) for configuration
          │  MQTT
          ▼
Java app (JavaFX + Paho): live charts, status indicator, alerts table,
                          threshold form, ack/reset commands
```

**Safety state machine:** `NORMAL → WARNING → CRITICAL (latched)`

| State | Trigger | Actions |
|---|---|---|
| NORMAL | all values within thresholds | RGB green, servo in operating position |
| WARNING | value above warning threshold (below critical) | RGB orange, intermittent buzzer, alert published |
| CRITICAL | temperature or displacement above critical threshold | servo to safe position, continuous buzzer, RGB red, OLED shows fault, **then** alert published |

**Boot logic:** load `config.json` → if missing, invalid or Wi-Fi connection fails → AP mode with captive portal. Otherwise → station mode, start all tasks.

## 5. Planned repository layout

```
project10/
├─ AGENTS.md
├─ wokwi.toml
├─ diagram.json
├─ firmware/
│  ├─ main.py              # boot logic, task launch
│  ├─ config.py            # load/save/validate config.json
│  ├─ state.py             # shared state object
│  ├─ drivers/             # bme280, hcsr04, ssd1306, servo, buzzer, rgb
│  └─ tasks/               # sensors, safety, display, network, portal
├─ java-app/
│  └─ src/main/java/...    # mqtt/, model/, ui/, service/
├─ docs/                   # architecture diagram, test results, screenshots
└─ tests/                  # test scenarios and measurement notes
```

## 6. MQTT contract (draft, freeze it in Phase 0)

Base topic: `<mqtt_base_topic>/<device_id>/...` (defaults: `projet10/esp32-sim-01`)

| Topic | Direction | Payload (JSON) |
|---|---|---|
| `.../telemetry` | ESP32 → Java | `{ "ts": 0, "temp": 24.5, "hum": 40.1, "dist": 35.2, "state": "NORMAL" }` |
| `.../alert` | ESP32 → Java | `{ "ts": 0, "type": "OVERHEAT", "value": 82.3, "level": "CRITICAL" }` |
| `.../status` | ESP32 → Java | `{ "online": true, "mode": "STA" }` (use MQTT last will for offline) |
| `.../cmd` | Java → ESP32 | `{ "cmd": "set_thresholds", "temp_warn": 60, "temp_crit": 80, "disp_warn": 5, "disp_crit": 15 }`, `{ "cmd": "ack" }`, `{ "cmd": "reset" }` |

Rules: telemetry about every 1 s, alerts immediately, QoS 0 for telemetry and QoS 1 for alerts and commands.

## 7. Phases

Each phase has a goal, tasks and a **Definition of Done (DoD)**. Do not start a phase before the DoD of its dependencies is met.

### Phase 0: Setup and contracts
**Goal:** a working toolchain and frozen interfaces so firmware and Java can be built in parallel.
- Install VS Code Wokwi extension, MicroPython ESP32 firmware, `mpremote`.
- Create the repo layout (section 5), `wokwi.toml`, an initial `diagram.json`.
- Create the Java project (Maven/Gradle, JavaFX, Paho) and confirm it builds and opens an empty window.
- Freeze the MQTT topics and JSON formats (section 6).
- **DoD:** Wokwi runs "hello world" on the ESP32; the Java app builds; the MQTT contract is written down.

### Phase 1: Hardware simulation and drivers
**Goal:** every device works on its own in the simulator.
- Complete `diagram.json`: BME280 (I2C), HC-SR04, servo, buzzer, SSD1306 OLED (I2C), RGB LED.
- One driver or wrapper per device, with a small standalone test script each.
- Define "abnormal displacement" (distance deviating from a calibrated baseline by more than X cm, and/or a high rate of change).
- **DoD:** each device is tested alone; readings and actuators behave as expected in Wokwi.

### Phase 2: Core multitasking and safety (no network yet)
**Goal:** the real-time heart of the system.
- Shared `state` object.
- `task_sensors`, `task_safety`, `task_display` with `uasyncio`.
- Safety state machine (section 4) with latched CRITICAL and operator reset by button.
- **DoD:** changing temperature or distance in Wokwi triggers WARNING and CRITICAL correctly; actuators react without any network; no blocking calls.

### Phase 3: Configuration and Flash storage
**Goal:** persistent, validated settings.
- `config.json` with Wi-Fi SSID/password, thresholds and MQTT settings.
- Load with defaults; handle missing or corrupted files without crashing.
- Validation of ranges and types; atomic write (write temp then rename).
- Safety task reads thresholds from config.
- **DoD:** a modified config survives reboot; a corrupted file falls back to defaults.

### Phase 4: Captive portal
**Goal:** operator can configure the device without code changes.
- Boot logic: no config or Wi-Fi failure → AP mode.
- Minimal async HTTP server with a form (SSID, password, thresholds); server-side validation.
- DNS catch-all so any URL redirects to the form.
- On submit: save `config.json`, then reboot into station mode.
- **Simulation note:** Wokwi cannot expose the AP to a real browser. Test handlers and page rendering in the simulator and show the AP-mode state on the OLED and serial. Demo the full portal on a real ESP32 if available.
- **DoD:** first boot with no config enters AP mode; submitting the form produces a valid `config.json`.

### Phase 5: Networking (MQTT)
**Goal:** reliable communication that never affects safety.
- Wi-Fi connection in Wokwi (`Wokwi-GUEST`) and broker connection.
- Publish telemetry (about 1 s) and alerts (immediate); subscribe to commands.
- Automatic reconnect with backoff; last-will `status`.
- Commands: `set_thresholds`, `ack`, `reset`.
- **DoD:** data reaches the broker; commands change behavior; unplugging the network during a fault does not stop the local safety reaction.

### Phase 6: Java interface
**Goal:** operator dashboard.
- `MqttService` class (Paho): connect, subscribe, publish, reconnect; exposes data through listeners or observable properties.
- JavaFX UI: live temperature and distance charts, status indicator (Normal/Warning/Critical), alerts table, thresholds form, Ack and Reset buttons, connection indicator.
- Optional: CSV or SQLite logging; export.
- **DoD:** the dashboard shows live data from the simulated ESP32 and can change thresholds and reset a latched fault.

### Phase 7: Testing, measurement and report
**Goal:** evidence for the expected deliverables.
- Test scenarios: overheat, abnormal displacement, network cut during a fault, corrupted config, first boot without config, broker unavailable, sensor read failure.
- Measure reaction time from fault detection to servo/buzzer activation (log timestamps in firmware).
- Produce: architecture diagram, task table, state machine diagram, screenshots, test results table.
- Prepare the demo script: portal, normal operation, fault injection, reset.
- **DoD:** all scenarios pass; reaction time measured and documented; report and demo ready.

## 8. Suggested execution order

`0 → 1 → 2 → 3 → 4 → 5 → 6 → 7`

The Java UI (Phase 6) can start in parallel after Phase 0, using a fake publisher, since the MQTT contract is frozen.

## 9. Status

- [x] Phase 0: Setup and contracts
- [x] Phase 1: Hardware simulation and drivers
- [x] Phase 2: Core multitasking and safety
- [x] Phase 3: Configuration and Flash storage
- [ ] Phase 4: Captive portal
- [ ] Phase 5: Networking (MQTT)
- [ ] Phase 6: Java interface
- [ ] Phase 7: Testing, measurement and report

### Phase 2 verification record (2026-12-06)

**Status: COMPLETE.** Desktop safety-logic tests passed (7/7), Python syntax
compilation passed, Wokwi diagram lint passed with one informational notice
(`board-esp32-devkit-c-v4` is undocumented), and the BME280 custom chip compiled
successfully. The Phase 2 firmware was uploaded and executed under Wokwi
MicroPython. The automated scenario in `tests/wokwi/phase2_safety.yaml`
completed successfully: temperature and distance each triggered WARNING and
CRITICAL, reset was refused while hot and accepted after cooling, critical
remained latched until reset, and the OLED critical screenshot was captured at
`tests/wokwi/phase2-critical.png`. The startup HC-SR04 baseline was 101.4 cm
with the 100 cm diagram setting. `machine.WDT(timeout=5000)` was probed and
enabled; the full scenario ran without a watchdog reset.

Measured actuation time from the confirming sample timestamp in the final
Wokwi run: temperature WARNING 10.195 ms, temperature CRITICAL 34.309 ms,
displacement WARNING 27.021 ms, and displacement CRITICAL 26.719 ms. The
two-consecutive-sample confirmation adds up to one fresh-sample interval before
the reported actuation time (about 200 ms for temperature and 50 ms for
distance). Sensor-failure escalation passed in the desktop tests; Wokwi's
automated scenario did not inject a failed sensor read. The Wokwi runner also
printed an RFC2217 socket-close warning after reporting scenario completion.

### Phase 3 verification record (2026-12-06)

**Status: COMPLETE.** PC configuration and safety tests passed (20/20), Python
compilation passed, `git diff --check` passed, and Wokwi diagram lint passed
with the same informational undocumented-board notice. All seven configuration
scenarios passed in the VS Code Wokwi simulator: first boot used defaults and
reported unprovisioned; valid config loaded and lowered the warning threshold;
malformed JSON fell back to defaults and was renamed to `.bad`; invalid
`temp_warn` fell back to 60 °C while the valid SSID remained; saved threshold
42 survived reboot and triggered WARNING at a 53.2 °C sample; valid `.tmp`
recovery loaded threshold 43 and triggered WARNING; and GPIO 4 factory reset
removed `config.json` and `.bad`, then booted with defaults and
`provisioned=False`. The Wokwi filesystem reset on a fresh simulator session
and retained uploaded files across soft reset. A direct rename probe reported
`DIRECT_RENAME=REPLACED` for an existing target, so `config.save()` did not
need its remove-then-rename fallback on this simulator filesystem. Interrupting
the running program in the REPL stopped safety-task watchdog feeding and caused
a watchdog reset; short `mpremote run` probes were used for the remaining checks.
The Wokwi CLI's monthly CI quota was exhausted, so the checks ran through the
VS Code simulator instead.

## 10. Agent working instructions

- Work on **one phase at a time**; state which phase you are on at the start of your answer.
- Before writing code, restate the assumptions (pins, thresholds, topics) and reuse what is already defined here.
- Keep functions small and commented; prefer clarity over cleverness (this is graded academic work).
- When a decision changes the architecture, MQTT contract or thresholds, **update this file** in the same change.
- After each phase, give a short test checklist the user can run in Wokwi or the Java app.
