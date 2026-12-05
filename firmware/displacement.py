"""Baseline-relative displacement measurements for HC-SR04 distance data."""

from time import ticks_diff

# A 5 cm deviation is a useful early warning for the simulator's nominal
# stationary baseline; 15 cm matches the critical displacement in the frozen
# MQTT contract. These are provisional defaults and will later come from config.
DISPLACEMENT_WARN_CM = 5.0
DISPLACEMENT_CRIT_CM = 15.0
CALIBRATION_SAMPLES = 5


def calibrate_baseline(sensor, samples=CALIBRATION_SAMPLES):
    """Calibrate from the median of valid sensor samples, or raise on failure."""
    baseline = sensor.median_cm(samples)
    if baseline is None:
        raise OSError("unable to calibrate displacement: no valid distance samples")
    return baseline


class Displacement:
    """Track absolute deviation (cm) and absolute rate of change (cm/s)."""

    def __init__(self, baseline_cm):
        self.baseline_cm = float(baseline_cm)
        self._previous_cm = None
        self._previous_ms = None

    @classmethod
    def calibrate(cls, sensor, samples=CALIBRATION_SAMPLES):
        """Create a monitor using the median of ``samples`` valid readings."""
        return cls(calibrate_baseline(sensor, samples))

    def update(self, distance_cm, now_ms):
        """Return ``(deviation_cm, rate_cm_s)``; first rate is ``None``."""
        if distance_cm is None:
            raise ValueError("distance reading is None")
        deviation = abs(float(distance_cm) - self.baseline_cm)
        rate = None
        if self._previous_cm is not None:
            elapsed_ms = ticks_diff(now_ms, self._previous_ms)
            if elapsed_ms > 0:
                rate = abs(float(distance_cm) - self._previous_cm) * 1000.0 / elapsed_ms
        self._previous_cm = float(distance_cm)
        self._previous_ms = now_ms
        return deviation, rate
