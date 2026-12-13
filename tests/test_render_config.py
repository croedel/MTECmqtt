import json
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from app.render_config import build_config, load_supervisor_mqtt_config, write_config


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
                "MQTT_DISABLE": False,
            },
        )

    def test_defaults_mqtt_disable_to_false(self):
        self.assertEqual(
            build_config({"debug": False}),
            {"DEBUG": False, "MQTT_DISABLE": False},
        )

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
                "MQTT_DISABLE": False,
            },
        )

    def test_loads_builtin_mqtt_credentials_from_supervisor(self):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {
                    "data": {
                        "host": "core-mosquitto",
                        "port": 1883,
                        "username": "addons",
                        "password": "supervisor-secret",
                    }
                }

        requested = {}

        def fake_get(url, **kwargs):
            requested["url"] = url
            requested.update(kwargs)
            return FakeResponse()

        config = {"MQTT_SERVER": "core-mosquitto", "MQTT_PORT": 1883}
        result = load_supervisor_mqtt_config(config, "supervisor-token", fake_get)

        self.assertEqual(result["MQTT_LOGIN"], "addons")
        self.assertEqual(result["MQTT_PASSWORD"], "supervisor-secret")
        self.assertEqual(requested["headers"]["Authorization"], "Bearer supervisor-token")

    def test_keeps_manual_mqtt_credentials(self):
        def fail_if_called(*args, **kwargs):
            self.fail("Supervisor must not override manually configured credentials")

        config = {
            "MQTT_SERVER": "core-mosquitto",
            "MQTT_PORT": 1883,
            "MQTT_LOGIN": "my-user",
            "MQTT_PASSWORD": "my-password",
        }

        self.assertIs(
            load_supervisor_mqtt_config(config, "supervisor-token", fail_if_called),
            config,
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
                    "MQTT_DISABLE": False,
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

    def test_mqtt_publish_reuses_connected_client_and_skips_disconnected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.yaml"
            config_file.write_text("MODBUS_IP: 127.0.0.1\n", encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    """
from types import SimpleNamespace
from mtecmqtt.mqtt import _publish_with_client

class FakeClient:
    def __init__(self, connected):
        self.connected = connected
        self.messages = []
    def is_connected(self):
        return self.connected
    def publish(self, topic, payload):
        self.messages.append((topic, payload))
        return SimpleNamespace(rc=0)

offline = FakeClient(False)
assert not _publish_with_client(offline, "MTEC/test", "1")
assert offline.messages == []

online = FakeClient(True)
assert _publish_with_client(online, "MTEC/test", "2")
assert online.messages == [("MTEC/test", "2")]
                    """,
                ],
                cwd=temp_dir,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
