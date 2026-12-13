#!/usr/bin/env python3
"""Translate Home Assistant app options into the existing MTECmqtt YAML config."""

import json
import os
from pathlib import Path

import yaml


OPTIONS_FILE = Path("/data/options.json")
CONFIG_FILE = Path("/data/config.yaml")

OPTION_MAP = {
    "modbus_ip": "MODBUS_IP",
    "modbus_port": "MODBUS_PORT",
    "modbus_slave": "MODBUS_SLAVE",
    "modbus_timeout": "MODBUS_TIMEOUT",
    "modbus_retries": "MODBUS_RETRIES",
    "modbus_framer": "MODBUS_FRAMER",
    "mqtt_server": "MQTT_SERVER",
    "mqtt_port": "MQTT_PORT",
    "mqtt_login": "MQTT_LOGIN",
    "mqtt_password": "MQTT_PASSWORD",
    "mqtt_topic": "MQTT_TOPIC",
    "mqtt_float_format": "MQTT_FLOAT_FORMAT",
    "refresh_now": "REFRESH_NOW",
    "refresh_day": "REFRESH_DAY",
    "refresh_total": "REFRESH_TOTAL",
    "refresh_config": "REFRESH_CONFIG",
    "hass_enable": "HASS_ENABLE",
    "hass_base_topic": "HASS_BASE_TOPIC",
    "hass_birth_gracetime": "HASS_BIRTH_GRACETIME",
    "debug": "DEBUG",
}


def main() -> None:
    with OPTIONS_FILE.open("r", encoding="utf-8") as options_file:
        options = json.load(options_file)

    config = {
        target: options[source]
        for source, target in OPTION_MAP.items()
        if source in options
    }

    CONFIG_FILE.write_text(
        yaml.safe_dump(config, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    os.chmod(CONFIG_FILE, 0o600)


if __name__ == "__main__":
    main()
