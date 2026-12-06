"""Phase 2 defaults; Phase 3 will move validated values to config.json."""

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
