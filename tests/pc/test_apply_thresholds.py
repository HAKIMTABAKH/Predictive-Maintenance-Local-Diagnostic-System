import unittest

from firmware.safety_logic import SafetyMachine
from firmware.thresholds import Thresholds


class ApplyThresholdTests(unittest.TestCase):
    def setUp(self):
        self.machine = SafetyMachine(Thresholds())

    def test_valid_update_applies(self):
        ok, errors = self.machine.apply_thresholds({
            "temp_warn": 50, "temp_crit": 70, "disp_warn": 4, "disp_crit": 12})
        self.assertTrue(ok, errors)
        self.assertEqual(self.machine.limits.TEMP_WARN, 50)
        self.assertEqual(self.machine.limits.DISP_CRIT_CM, 12)

    def test_invalid_update_is_rejected_whole(self):
        before = self.machine.limits.as_dict()
        ok, errors = self.machine.apply_thresholds({"temp_warn": 75, "temp_crit": 70,
                                                    "disp_warn": 4, "disp_crit": 12})
        self.assertFalse(ok)
        self.assertTrue(errors)
        self.assertEqual(self.machine.limits.as_dict(), before)

    def test_critical_stays_latched_after_update(self):
        sample = {"temp": 81, "deviation": 0, "rate": 0, "sensor_failures": {},
                  "temp_seq": 1, "dist_seq": 1}
        self.machine.update(sample, 1)
        sample["temp_seq"] = 2
        self.machine.update(sample, 2)
        self.assertEqual(self.machine.state, SafetyMachine.CRITICAL)
        ok, errors = self.machine.apply_thresholds({"temp_warn": 50, "temp_crit": 85,
                                                    "disp_warn": 4, "disp_crit": 12})
        self.assertTrue(ok, errors)
        self.assertEqual(self.machine.state, SafetyMachine.CRITICAL)


if __name__ == "__main__":
    unittest.main()
