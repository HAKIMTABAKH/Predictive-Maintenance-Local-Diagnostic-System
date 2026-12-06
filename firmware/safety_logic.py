"""Hardware-independent safety state machine, also importable on desktop Python."""
try:
    from . import thresholds as defaults
    from . import config as config_store
except ImportError:
    import thresholds as defaults
    import config as config_store


class SafetyMachine:
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

    def __init__(self, thresholds=None):
        self.limits = thresholds or defaults
        self.state = self.NORMAL
        self.fault_type = None
        self.fault_value = None
        self._critical_count = 0
        self._critical_source = None
        self._critical_sequence = None
        self._warning_clear_count = 0
        self._last_sample = {}

    def apply_thresholds(self, new_thresholds):
        """Validate all four limits, then replace them as one atomic update."""
        if not isinstance(new_thresholds, dict):
            return False, ["thresholds must be an object"]
        candidate = self.limits.as_dict() if hasattr(self.limits, "as_dict") else {
            "temp_warn": self.limits.TEMP_WARN, "temp_crit": self.limits.TEMP_CRIT,
            "disp_warn": self.limits.DISP_WARN_CM, "disp_crit": self.limits.DISP_CRIT_CM}
        candidate.update(new_thresholds)
        clean, errors = config_store.validate(dict(config_store.DEFAULTS, **candidate))
        # Only threshold fields are accepted here; other config keys are ignored.
        if errors:
            return False, errors
        updated = defaults.Thresholds(clean)
        # Preserve custom non-config safety constants if supplied by a caller.
        for name in ("RATE_LIMIT_CM_S", "TEMP_HYSTERESIS", "DISP_HYSTERESIS_CM",
                     "RATE_HYSTERESIS_CM_S", "WARNING_CLEAR_SAMPLES",
                     "CRITICAL_SAMPLES", "SENSOR_FAIL_WARNING", "SENSOR_FAIL_CRITICAL"):
            if hasattr(self.limits, name):
                setattr(updated, name, getattr(self.limits, name))
        self.limits = updated
        return True, []

    def persist_thresholds(self, config_data=None):
        """Explicitly persist current thresholds; caller controls Flash writes."""
        if config_data is None:
            config_data, _ = config_store.load()
        updated = dict(config_data)
        updated.update(self.limits.as_dict() if hasattr(self.limits, "as_dict") else {
            "temp_warn": self.limits.TEMP_WARN, "temp_crit": self.limits.TEMP_CRIT,
            "disp_warn": self.limits.DISP_WARN_CM, "disp_crit": self.limits.DISP_CRIT_CM})
        return config_store.save(updated)

    def _fault(self, sample, critical=False):
        failures = sample.get("sensor_failures", {})
        for sensor in ("temperature", "distance"):
            count = failures.get(sensor, 0)
            if count >= self.limits.SENSOR_FAIL_CRITICAL:
                return "SENSOR_FAIL", sensor.upper()
        if critical:
            temp = sample.get("temp")
            deviation = sample.get("deviation")
            if temp is not None and temp >= self.limits.TEMP_CRIT:
                return "OVERHEAT", temp
            if deviation is not None and deviation >= self.limits.DISP_CRIT_CM:
                return "DISPLACEMENT", deviation
        for sensor in ("temperature", "distance"):
            if failures.get(sensor, 0) >= self.limits.SENSOR_FAIL_WARNING:
                return "SENSOR_FAIL", sensor.upper()
        temp, deviation, rate = sample.get("temp"), sample.get("deviation"), sample.get("rate")
        if temp is not None and temp >= self.limits.TEMP_WARN:
            return "OVERHEAT", temp
        if deviation is not None and deviation >= self.limits.DISP_WARN_CM:
            return "DISPLACEMENT", deviation
        if rate is not None and rate >= self.limits.RATE_LIMIT_CM_S:
            return "RATE", rate
        return None, None

    def _below_warning(self, sample):
        temp, dev, rate = sample.get("temp"), sample.get("deviation"), sample.get("rate")
        return ((temp is None or temp < self.limits.TEMP_WARN - self.limits.TEMP_HYSTERESIS)
                and (dev is None or dev < self.limits.DISP_WARN_CM - self.limits.DISP_HYSTERESIS_CM)
                and (rate is None or rate < self.limits.RATE_LIMIT_CM_S - self.limits.RATE_HYSTERESIS_CM_S)
                and all(v < self.limits.SENSOR_FAIL_WARNING
                        for v in sample.get("sensor_failures", {}).values()))

    def update(self, sample, now_ms):
        """Consume one sample and return ``(state, event_or_none)``.

        Event is a dict with transition, fault_type, value and timestamp.
        """
        self._last_sample = sample
        if self.state == self.CRITICAL:
            return self.state, None
        failures = sample.get("sensor_failures", {})
        critical_sensor_fail = any(v >= self.limits.SENSOR_FAIL_CRITICAL for v in failures.values())
        temp, dev = sample.get("temp"), sample.get("deviation")
        if temp is not None and temp >= self.limits.TEMP_CRIT:
            source, sequence = "temperature", sample.get("temp_seq")
        elif dev is not None and dev >= self.limits.DISP_CRIT_CM:
            source, sequence = "distance", sample.get("dist_seq")
        else:
            source, sequence = None, None
        if source is None:
            self._critical_count = 0
            self._critical_source = self._critical_sequence = None
        elif source != self._critical_source:
            self._critical_source = source
            self._critical_sequence = sequence
            self._critical_count = 1
        elif sequence is None or sequence != self._critical_sequence:
            self._critical_count += 1
            self._critical_sequence = sequence
        if critical_sensor_fail or self._critical_count >= self.limits.CRITICAL_SAMPLES:
            old = self.state
            self.state = self.CRITICAL
            self.fault_type, self.fault_value = self._fault(sample, critical=True)
            return self.state, self._event(old, now_ms)

        fault_type, value = self._fault(sample)
        if fault_type:
            self._warning_clear_count = 0
            if self.state != self.WARNING:
                old = self.state
                self.state = self.WARNING
                self.fault_type, self.fault_value = fault_type, value
                return self.state, self._event(old, now_ms)
            self.fault_type, self.fault_value = fault_type, value
        elif self.state == self.WARNING:
            if self._below_warning(sample):
                self._warning_clear_count += 1
                if self._warning_clear_count >= self.limits.WARNING_CLEAR_SAMPLES:
                    old = self.state
                    self.state = self.NORMAL
                    self.fault_type = self.fault_value = None
                    self._warning_clear_count = 0
                    return self.state, self._event(old, now_ms)
            else:
                self._warning_clear_count = 0
        return self.state, None

    def _event(self, old_state, now_ms):
        return {"transition": (old_state, self.state), "fault_type": self.fault_type,
                "value": self.fault_value, "now_ms": now_ms}

    def request_reset(self, source):
        """Reset a latched fault only while current measurements are below warning."""
        if self.state != self.CRITICAL:
            return False, "not in CRITICAL state"
        if not self._below_warning(self._last_sample):
            return False, "values or sensor failures remain above WARNING limits"
        self.state = self.NORMAL
        self.fault_type = self.fault_value = None
        self._critical_count = self._warning_clear_count = 0
        self._critical_source = self._critical_sequence = None
        return True, "reset accepted from {}".format(source)
