# Phase 3 configuration and Flash storage

The on-device file is `/config.json`. `firmware/config.example.json` shows the
schema; credentials in it are placeholders only.

| Key | Type and range | Default | Changed by |
|---|---|---|---|
| `schema_version` | integer, currently 1 | `1` | Firmware/schema migration |
| `device_id` | lowercase letters, digits, hyphen; 1–32 chars | `esp32-sim-01` | Operator/configuration |
| `wifi_ssid` | string, 0–32 chars; empty is unprovisioned | `""` | Operator/configuration |
| `wifi_password` | string, empty or 8–63 chars | `""` | Operator/configuration |
| `temp_warn` | number, −40..85 °C; less than critical | `60` | Operator/configuration |
| `temp_crit` | number, −40..85 °C; greater than warning | `80` | Operator/configuration |
| `disp_warn` | number, 1..400 cm; less than critical | `5` | Operator/configuration |
| `disp_crit` | number, 1..400 cm; greater than warning | `15` | Operator/configuration |
| `mqtt_host` | non-empty string without spaces | `broker.example.com` | Operator/configuration |
| `mqtt_port` | integer, 1..65535 | `1883` | Operator/configuration |
| `mqtt_base_topic` | non-empty string without spaces | `projet10` | Operator/configuration |

`load()` reads and validates each key. Missing or malformed keys use that key's
default and produce `INVALID_FIELDS`; pair-order failures reset both limits in
that pair. Unknown keys are ignored. A JSON parse failure moves the broken
file to `/config.json.bad` and uses defaults. If the main file is absent, a
valid `/config.json.tmp` is recovered.

`save()` validates before writing and refuses any input with validation
errors. It writes `/config.json.tmp`, flushes and closes it, calls `os.sync()`
when available, and renames it over `/config.json`. If replacement rename is
unsupported, it removes the old target and retries the rename. This fallback
has a small power-loss window between removal and rename.
In Wokwi, `config.save()` successfully replaced an existing `config.json` and
the new value survived reboot. The direct rename probe reported
`DIRECT_RENAME=REPLACED` with the new target contents, so the simulator's
filesystem supports rename over an existing target and the fallback was not
needed in this run.
Uploaded files did survive an `mpremote` soft reset. A fresh Wokwi session
started with only `boot.py`, so simulator files do not persist across a full
session restart.

Configuration is written only when an operator changes it. Runtime safety
threshold updates are in-memory unless the caller explicitly invokes
`SafetyMachine.persist_thresholds(config_data)`, avoiding Flash wear on each
sample. Factory reset removes the main, temporary, and corrupt backup files.
