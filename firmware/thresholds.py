"""Safety defaults and a runtime container populated from validated config."""

TEMP_WARN = 60.0       # degrees C
TEMP_CRIT = 80.0       # degrees C
DISP_WARN_CM = 5.0     # absolute deviation from startup baseline
DISP_CRIT_CM = 15.0
RATE_LIMIT_CM_S = 100.0  # fast movement also raises WARNING

TEMP_HYSTERESIS = 2.0
DISP_HYSTERESIS_CM = 1.0
RATE_HYSTERESIS_CM_S = 10.0
WARNING_CLEAR_SAMPLES = 3
CRITICAL_SAMPLES = 2  # adds one sample interval: ~200 ms temp / ~50 ms distance

SENSOR_FAIL_WARNING = 3
SENSOR_FAIL_CRITICAL = 10


class Thresholds:
    """Safety limits from config, plus unchanged Phase 2 safety constants."""
    def __init__(self, config=None):
        config = config or {}
        self.TEMP_WARN = config.get("temp_warn", TEMP_WARN)
        self.TEMP_CRIT = config.get("temp_crit", TEMP_CRIT)
        self.DISP_WARN_CM = config.get("disp_warn", DISP_WARN_CM)
        self.DISP_CRIT_CM = config.get("disp_crit", DISP_CRIT_CM)
        self.RATE_LIMIT_CM_S = RATE_LIMIT_CM_S
        self.TEMP_HYSTERESIS = TEMP_HYSTERESIS
        self.DISP_HYSTERESIS_CM = DISP_HYSTERESIS_CM
        self.RATE_HYSTERESIS_CM_S = RATE_HYSTERESIS_CM_S
        self.WARNING_CLEAR_SAMPLES = WARNING_CLEAR_SAMPLES
        self.CRITICAL_SAMPLES = CRITICAL_SAMPLES
        self.SENSOR_FAIL_WARNING = SENSOR_FAIL_WARNING
        self.SENSOR_FAIL_CRITICAL = SENSOR_FAIL_CRITICAL

    def as_dict(self):
        return {"temp_warn": self.TEMP_WARN, "temp_crit": self.TEMP_CRIT,
                "disp_warn": self.DISP_WARN_CM, "disp_crit": self.DISP_CRIT_CM}
