"""Validated, desktop-testable configuration and MicroPython Flash storage."""
try:
    import ujson as json
except ImportError:  # Desktop Python
    import json

try:
    from . import thresholds
except ImportError:
    import thresholds

CONFIG_PATH = "/config.json"
TEMP_PATH = "/config.json.tmp"
BAD_PATH = "/config.json.bad"
LAST_ERRORS = []

DEFAULTS = {
    "schema_version": 1,
    "device_id": "esp32-sim-01",
    "wifi_ssid": "",
    "wifi_password": "",
    "temp_warn": thresholds.TEMP_WARN,
    "temp_crit": thresholds.TEMP_CRIT,
    "disp_warn": thresholds.DISP_WARN_CM,
    "disp_crit": thresholds.DISP_CRIT_CM,
    "mqtt_host": "broker.example.com",
    "mqtt_port": 1883,
    "mqtt_base_topic": "projet10",
}


def _number(value):
    return type(value) in (int, float)


def validate(cfg):
    """Return (clean config, errors), falling back independently per key."""
    errors = []
    if not isinstance(cfg, dict):
        return dict(DEFAULTS), ["config must be an object"]
    clean = {}
    for key, default in DEFAULTS.items():
        if key not in cfg:
            errors.append("{}: missing; default used".format(key))
        value = cfg.get(key, default)
        valid = True
        if key == "schema_version":
            valid = type(value) is int and value == 1
        elif key in ("temp_warn", "temp_crit"):
            valid = _number(value) and -40 <= value <= 85
        elif key in ("disp_warn", "disp_crit"):
            valid = _number(value) and 1 <= value <= 400
        elif key == "mqtt_port":
            valid = type(value) is int and 1 <= value <= 65535
        elif key == "wifi_ssid":
            valid = isinstance(value, str) and len(value) <= 32
        elif key == "wifi_password":
            valid = isinstance(value, str) and (value == "" or 8 <= len(value) <= 63)
        elif key == "mqtt_host":
            valid = isinstance(value, str) and bool(value) and not any(c.isspace() for c in value)
        elif key == "device_id":
            valid = (isinstance(value, str) and 1 <= len(value) <= 32
                     and all(c in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in value))
        elif key == "mqtt_base_topic":
            valid = isinstance(value, str) and bool(value) and not any(c.isspace() for c in value)
        if not valid:
            errors.append("{}: invalid value; default used".format(key))
            value = default
        clean[key] = value
    for warn, crit in (("temp_warn", "temp_crit"), ("disp_warn", "disp_crit")):
        if clean[warn] >= clean[crit]:
            errors.append("{} must be less than {}; defaults used for both".format(warn, crit))
            clean[warn], clean[crit] = DEFAULTS[warn], DEFAULTS[crit]
    return clean, errors


def redacted(cfg):
    """Return a copy suitable for logs, with the Wi-Fi password concealed."""
    result = dict(cfg)
    if "wifi_password" in result:
        result["wifi_password"] = "<redacted>" if result["wifi_password"] else ""
    return result


def is_provisioned(cfg):
    return bool(cfg.get("wifi_ssid"))


def _read(path):
    with open(path, "r") as handle:
        return json.load(handle)


def _rename_bad():
    try:
        try:
            import os
            os.remove(BAD_PATH)
        except OSError:
            pass
        import os
        os.rename(CONFIG_PATH, BAD_PATH)
    except Exception:
        pass


def load():
    """Load config safely; recover a valid temp file if main is absent."""
    global LAST_ERRORS
    LAST_ERRORS = []
    try:
        raw = _read(CONFIG_PATH)
    except OSError:
        try:
            raw = _read(TEMP_PATH)
        except Exception:
            return dict(DEFAULTS), "MISSING"
        clean, errors = validate(raw)
        if errors:
            LAST_ERRORS = errors
            return dict(DEFAULTS), "MISSING"
        try:
            import os
            os.rename(TEMP_PATH, CONFIG_PATH)
        except Exception:
            pass
        return clean, "OK"
    except Exception:
        _rename_bad()
        return dict(DEFAULTS), "CORRUPT"
    clean, errors = validate(raw)
    LAST_ERRORS = errors
    return clean, "INVALID_FIELDS" if errors else "OK"


def save(cfg):
    """Validate and atomically replace config.json; never persist bad fields."""
    clean, errors = validate(cfg)
    if errors:
        return False, errors
    try:
        import os
        with open(TEMP_PATH, "w") as handle:
            json.dump(clean, handle)
            handle.flush()
        sync = getattr(os, "sync", None)
        if sync:
            sync()
        try:
            os.rename(TEMP_PATH, CONFIG_PATH)
        except OSError:
            # Some MicroPython filesystems do not replace an existing target.
            try:
                os.remove(CONFIG_PATH)
            except OSError:
                pass
            os.rename(TEMP_PATH, CONFIG_PATH)
        return True, []
    except Exception as exc:
        return False, ["write failed: {}".format(exc)]


def factory_reset():
    """Remove configuration artifacts and report the paths actually deleted."""
    removed = []
    try:
        import os
        for path in (CONFIG_PATH, TEMP_PATH, BAD_PATH):
            try:
                os.remove(path)
                removed.append(path)
            except OSError:
                pass
    except Exception:
        pass
    return removed
