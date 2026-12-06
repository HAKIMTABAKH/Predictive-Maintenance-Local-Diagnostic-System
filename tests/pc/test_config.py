import json
import os
import tempfile
import unittest

from firmware import config


class ConfigTests(unittest.TestCase):
    def test_valid_and_unknown_key(self):
        cfg, errors = config.validate(dict(config.DEFAULTS, extra="ignored"))
        self.assertEqual(errors, [])
        self.assertNotIn("extra", cfg)

    def test_missing_key_uses_default_and_reports(self):
        cfg, errors = config.validate({"wifi_ssid": "plant"})
        self.assertEqual(cfg["temp_warn"], config.DEFAULTS["temp_warn"])
        self.assertTrue(errors)

    def test_wrong_types_fall_back(self):
        cfg, errors = config.validate(dict(config.DEFAULTS, mqtt_port="1883", temp_warn="60"))
        self.assertGreaterEqual(len(errors), 2)
        self.assertEqual(cfg["mqtt_port"], config.DEFAULTS["mqtt_port"])
        self.assertEqual(cfg["temp_warn"], config.DEFAULTS["temp_warn"])

    def test_bad_pairs_reset_both(self):
        value = dict(config.DEFAULTS, temp_warn=81, temp_crit=80, disp_warn=20, disp_crit=15)
        cfg, errors = config.validate(value)
        self.assertEqual(cfg["temp_warn"], config.DEFAULTS["temp_warn"])
        self.assertEqual(cfg["temp_crit"], config.DEFAULTS["temp_crit"])
        self.assertEqual(cfg["disp_warn"], config.DEFAULTS["disp_warn"])
        self.assertEqual(cfg["disp_crit"], config.DEFAULTS["disp_crit"])
        self.assertEqual(len(errors), 2)

    def test_ranges_password_and_device_id(self):
        for field, value in (("temp_crit", 86), ("disp_crit", 401),
                             ("wifi_password", "short"), ("device_id", "Bad_ID")):
            cfg, errors = config.validate(dict(config.DEFAULTS, **{field: value}))
            self.assertTrue(errors, field)
            self.assertEqual(cfg[field], config.DEFAULTS[field])
        for password in ("", "12345678", "x" * 63):
            self.assertEqual(config.validate(dict(config.DEFAULTS, wifi_password=password))[1], [])

    def test_redacted_hides_password(self):
        cfg = dict(config.DEFAULTS, wifi_password="secret123")
        self.assertNotEqual(config.redacted(cfg)["wifi_password"], "secret123")
        self.assertEqual(cfg["wifi_password"], "secret123")

    def test_load_invalid_field_uses_only_its_default(self):
        with tempfile.TemporaryDirectory() as root:
            paths = (config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH)
            config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = [os.path.join(root, p[1:]) for p in paths]
            try:
                stored = dict(config.DEFAULTS, wifi_ssid="plant", temp_warn="60")
                with open(config.CONFIG_PATH, "w") as handle:
                    json.dump(stored, handle)
                cfg, status = config.load()
                self.assertEqual(status, "INVALID_FIELDS")
                self.assertEqual(cfg["wifi_ssid"], "plant")
                self.assertEqual(cfg["temp_warn"], config.DEFAULTS["temp_warn"])
                self.assertTrue(any("temp_warn" in error for error in config.LAST_ERRORS))
            finally:
                config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = paths

    def test_save_reload_and_replace_existing_file(self):
        with tempfile.TemporaryDirectory() as root:
            paths = (config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH)
            config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = [os.path.join(root, p[1:]) for p in paths]
            try:
                first = dict(config.DEFAULTS, wifi_ssid="plant-a", temp_warn=55)
                second = dict(config.DEFAULTS, wifi_ssid="plant-b", temp_warn=50)
                self.assertEqual(config.save(first), (True, []))
                self.assertEqual(config.save(second), (True, []))
                # A fresh load models a reboot and also checks replace-on-rename here.
                loaded, status = config.load()
                self.assertEqual(status, "OK")
                self.assertEqual(loaded["wifi_ssid"], "plant-b")
                self.assertEqual(loaded["temp_warn"], 50)
                self.assertFalse(os.path.exists(config.TEMP_PATH))
            finally:
                config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = paths

    def test_save_refuses_invalid_data_and_factory_reset_removes_artifacts(self):
        with tempfile.TemporaryDirectory() as root:
            paths = (config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH)
            config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = [os.path.join(root, p[1:]) for p in paths]
            temp_paths = (config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH)
            try:
                self.assertFalse(config.save(dict(config.DEFAULTS, mqtt_port="1883"))[0])
                for path in temp_paths:
                    with open(path, "w") as handle:
                        handle.write("artifact")
                removed = config.factory_reset()
                self.assertEqual(set(removed), set(temp_paths))
                self.assertFalse(any(os.path.exists(path) for path in temp_paths))
            finally:
                config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = paths

    def test_load_corrupt_and_recover_temp(self):
        with tempfile.TemporaryDirectory() as root:
            paths = (config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH)
            config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = [os.path.join(root, p[1:]) for p in paths]
            try:
                with open(config.CONFIG_PATH, "w") as handle:
                    handle.write("{")
                cfg, status = config.load()
                self.assertEqual(status, "CORRUPT")
                self.assertTrue(os.path.exists(config.BAD_PATH))
                with open(config.TEMP_PATH, "w") as handle:
                    json.dump(config.DEFAULTS, handle)
                cfg, status = config.load()
                self.assertEqual(status, "OK")
                self.assertTrue(os.path.exists(config.CONFIG_PATH))
            finally:
                config.CONFIG_PATH, config.TEMP_PATH, config.BAD_PATH = paths


if __name__ == "__main__":
    unittest.main()
