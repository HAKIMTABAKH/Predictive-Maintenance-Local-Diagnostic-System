# MQTT contract (Phase 0)

The contract follows Section 6 of the repository `AGENTS.md`. The default device ID is `esp32-sim-01`. Configure `mqtt_base_topic` (default `projet10`) and `device_id` independently; compose the device root as `<mqtt_base_topic>/<device_id>`, for example `projet10/esp32-sim-01`. The configuration schema also includes `schema_version` (currently 1), Wi-Fi credentials, and warning/critical temperature and displacement thresholds; see `firmware/config.example.json`.

| Topic suffix | Direction | JSON payload | QoS |
|---|---|---|---|
| `/telemetry` | ESP32 → Java | `{"ts":0,"temp":24.5,"hum":40.1,"dist":35.2,"state":"NORMAL"}` | 0 |
| `/alert` | ESP32 → Java | `{"ts":0,"type":"OVERHEAT","value":82.3,"level":"CRITICAL"}` | 1 |
| `/status` | ESP32 → Java | `{"online":true,"mode":"STA"}`; MQTT last will reports offline | 1 |
| `/cmd` | Java → ESP32 | See command payloads below | 1 |

Telemetry is published about once per second. Alerts are published immediately. Commands are:

```json
{"cmd":"set_thresholds","temp_warn":60,"temp_crit":80,"disp_warn":5,"disp_crit":15}
{"cmd":"ack"}
{"cmd":"reset"}
```

JSON field names and example values match `AGENTS.md`, with `disp_warn` added to the `set_thresholds` example so runtime updates include both displacement limits. Java model types live under `org.projet10.model` and use Gson for serialization and parsing. This documents the interface only; MQTT transport behavior is not implemented in Phase 0.
