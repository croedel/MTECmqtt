import json
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from app.render_config import build_config, write_config


class BuildConfigTests(unittest.TestCase):
    def test_maps_supervisor_options_to_application_keys(self):
        options = {
            "modbus_ip": "192.0.2.10",
            "modbus_port": 502,
            "mqtt_password": "secret: # value",
            "hass_enable": True,
            "unknown_option": "ignored",
        }

        self.assertEqual(
            build_config(options),
            {
                "MODBUS_IP": "192.0.2.10",
                "MODBUS_PORT": 502,
                "MQTT_PASSWORD": "secret: # value",
                "HASS_ENABLE": True,
            },
        )

    def test_missing_optional_options_are_omitted(self):
        self.assertEqual(build_config({"debug": False}), {"DEBUG": False})

    def test_trims_whitespace_from_network_hosts(self):
        self.assertEqual(
            build_config(
                {
                    "modbus_ip": " 192.168.178.111 ",
                    "mqtt_server": " core-mosquitto ",
                }
            ),
            {
                "MODBUS_IP": "192.168.178.111",
                "MQTT_SERVER": "core-mosquitto",
            },
        )


class WriteConfigTests(unittest.TestCase):
    def test_writes_parseable_yaml_with_restricted_permissions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            options_file = Path(temp_dir) / "options.json"
            config_file = Path(temp_dir) / "config.yaml"
            options_file.write_text(
                json.dumps(
                    {
                        "mqtt_server": "core-mosquitto",
                        "mqtt_password": "secret: # value",
                        "hass_enable": True,
                    }
                ),
                encoding="utf-8",
            )

            write_config(options_file, config_file)

            self.assertEqual(
                yaml.safe_load(config_file.read_text(encoding="utf-8")),
                {
                    "MQTT_SERVER": "core-mosquitto",
                    "MQTT_PASSWORD": "secret: # value",
                    "HASS_ENABLE": True,
                },
            )
            self.assertEqual(stat.S_IMODE(config_file.stat().st_mode), 0o600)


class RuntimeImportTests(unittest.TestCase):
    def test_application_entrypoint_imports_with_installed_pymodbus(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.yaml"
            config_file.write_text("MODBUS_IP: 127.0.0.1\n", encoding="utf-8")
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "from mtecmqtt.mtec_mqtt import main",
                ],
                cwd=temp_dir,
                check=True,
                capture_output=True,
                text=True,
            )


if __name__ == "__main__":
    unittest.main()
