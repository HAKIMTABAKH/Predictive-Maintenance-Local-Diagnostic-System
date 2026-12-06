"""Shared telemetry and task signals for the Phase 2 runtime."""
import uasyncio as asyncio


class State:
    def __init__(self):
        self.temp = None
        self.hum = None
        self.dist = None
        self.deviation = None
        self.rate = None
        self.safety_state = "NORMAL"
        self.fault_type = None
        self.fault_value = None
        self.sensor_failures = {"temperature": 0, "distance": 0}
        self.sample_acquired_us = None
        self.last_sample_ms = None
        self.temp_seq = 0
        self.dist_seq = 0
        self.reaction_us = None
        self.reaction_times_us = []
        self.new_sample = asyncio.Event()
        self.state_changed = asyncio.Event()

    def sample(self):
        return {
            "temp": self.temp, "hum": self.hum, "dist": self.dist,
            "deviation": self.deviation, "rate": self.rate,
            "sensor_failures": dict(self.sensor_failures),
            "temp_seq": self.temp_seq, "dist_seq": self.dist_seq,
        }
