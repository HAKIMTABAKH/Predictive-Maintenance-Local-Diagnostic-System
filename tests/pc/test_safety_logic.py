import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from firmware.safety_logic import SafetyMachine


def sample(temp=25, deviation=0, rate=0, failures=None):
    return {"temp": temp, "deviation": deviation, "rate": rate,
            "sensor_failures": failures or {"temperature": 0, "distance": 0}}


class SafetyMachineTests(unittest.TestCase):
    def test_normal_warning_critical(self):
        machine = SafetyMachine()
        self.assertEqual(machine.update(sample(temp=60), 1)[0], "WARNING")
        self.assertEqual(machine.update(sample(temp=80), 2)[0], "WARNING")
        state, event = machine.update(sample(temp=80), 3)
        self.assertEqual(state, "CRITICAL")
        self.assertEqual(event["fault_type"], "OVERHEAT")

    def test_single_critical_spike_rejected(self):
        machine = SafetyMachine()
        self.assertEqual(machine.update(sample(deviation=16), 1)[0], "WARNING")
        machine.update(sample(), 2)
        machine.update(sample(), 3)
        self.assertEqual(machine.update(sample(), 4)[0], "NORMAL")

    def test_critical_latches_and_reset_policy(self):
        machine = SafetyMachine()
        machine.update(sample(deviation=16), 1)
        machine.update(sample(deviation=16), 2)
        self.assertEqual(machine.request_reset("button"), (False, "values or sensor failures remain above WARNING limits"))
        machine.update(sample(), 3)
        self.assertEqual(machine.request_reset("button"), (True, "reset accepted from button"))

    def test_hysteresis_and_clear_count(self):
        machine = SafetyMachine()
        machine.update(sample(deviation=6), 1)
        self.assertEqual(machine.update(sample(deviation=4.5), 2)[0], "WARNING")
        machine.update(sample(deviation=3), 3)
        self.assertEqual(machine.update(sample(deviation=3), 4)[0], "WARNING")
        self.assertEqual(machine.update(sample(deviation=3), 5)[0], "NORMAL")

    def test_sensor_failure_escalation(self):
        machine = SafetyMachine()
        for count in (1, 2):
            self.assertEqual(machine.update(sample(failures={"temperature": count, "distance": 0}), count)[0], "NORMAL")
        self.assertEqual(machine.update(sample(failures={"temperature": 3, "distance": 0}), 3)[0], "WARNING")
        self.assertEqual(machine.update(sample(failures={"temperature": 10, "distance": 0}), 4)[0], "CRITICAL")

    def test_simultaneous_faults_report_critical_temperature_first(self):
        machine = SafetyMachine()
        machine.update(sample(temp=80, deviation=16), 1)
        _, event = machine.update(sample(temp=80, deviation=16), 2)
        self.assertEqual(event["fault_type"], "OVERHEAT")

    def test_warning_to_normal(self):
        machine = SafetyMachine()
        machine.update(sample(temp=60), 1)
        self.assertEqual(machine.update(sample(temp=25), 2)[0], "WARNING")
        machine.update(sample(temp=25), 3)
        self.assertEqual(machine.update(sample(temp=25), 4)[0], "NORMAL")


if __name__ == "__main__":
    unittest.main()
