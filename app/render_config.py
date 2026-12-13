#!/usr/bin/env python3
"""Translate Home Assistant app options into the existing MTECmqtt YAML config."""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Mapping

import requests
import yaml


OPTIONS_FILE = Path("/data/options.json")
CONFIG_FILE = Path("/data/config.yaml")
SUPERVISOR_MQTT_URL = "http://supervisor/services/mqtt"
LOGGER = logging.getLogger(__name__)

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
    config.setdefault("MQTT_DISABLE", False)
    for key in ("MODBUS_IP", "MQTT_SERVER"):
        value = config.get(key)
        if isinstance(value, str):
            config[key] = value.strip()
    return config


def load_supervisor_mqtt_config(
    config: Dict[str, Any],
    token: str,
    get: Any = requests.get,
) -> Dict[str, Any]:
    """Use Supervisor-provided credentials for the built-in Mosquitto broker."""
    if config.get("MQTT_SERVER") != "core-mosquitto":
        return config
    if config.get("MQTT_LOGIN") or config.get("MQTT_PASSWORD"):
        return config

    try:
        response = get(
            SUPERVISOR_MQTT_URL,
            headers={"Authorization": f"Bearer {token}"},
            timeout=5,
        )
        response.raise_for_status()
        service_config = response.json()["data"]
    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        LOGGER.warning("Could not load MQTT credentials from Supervisor: %s", error)
        return config

    config["MQTT_SERVER"] = service_config.get("host", config["MQTT_SERVER"])
    config["MQTT_PORT"] = service_config.get("port", config["MQTT_PORT"])
    config["MQTT_LOGIN"] = service_config.get("username", "")
    config["MQTT_PASSWORD"] = service_config.get("password", "")
    LOGGER.info("Loaded MQTT connection settings from Home Assistant Supervisor")
    return config


def write_config(
    options_file: Path = OPTIONS_FILE,
    config_file: Path = CONFIG_FILE,
) -> None:
    """Create the application config from Supervisor's options JSON."""
    with options_file.open("r", encoding="utf-8") as source:
        options = json.load(source)

    config = build_config(options)
    supervisor_token = os.environ.get("SUPERVISOR_TOKEN")
    if supervisor_token:
        config = load_supervisor_mqtt_config(config, supervisor_token)
    config_file.write_text(
        yaml.safe_dump(config, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    os.chmod(config_file, 0o600)


if __name__ == "__main__":
    write_config()
