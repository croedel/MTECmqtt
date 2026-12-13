#!/usr/bin/env python3
"""Translate Home Assistant app options into the existing MTECmqtt YAML config."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Mapping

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


def build_config(options: Mapping[str, Any]) -> Dict[str, Any]:
    """Map Supervisor option names to the existing MTECmqtt config keys."""
    config = {
        target: options[source]
        for source, target in OPTION_MAP.items()
        if source in options
    }
    for key in ("MODBUS_IP", "MQTT_SERVER"):
        value = config.get(key)
        if isinstance(value, str):
            config[key] = value.strip()
    return config


def write_config(
    options_file: Path = OPTIONS_FILE,
    config_file: Path = CONFIG_FILE,
) -> None:
    """Create the application config from Supervisor's options JSON."""
    with options_file.open("r", encoding="utf-8") as source:
        options = json.load(source)

    config = build_config(options)
    config_file.write_text(
        yaml.safe_dump(config, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    os.chmod(config_file, 0o600)


if __name__ == "__main__":
    write_config()
