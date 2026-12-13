#!/usr/bin/env python3
"""
MQTT client base implemantation
(c) 2024 by Christian Rödel 
"""
import logging
from mtecmqtt.config import cfg
import time
from threading import Event

try:
  import paho.mqtt.client as mqttcl
except Exception as e:
  logging.warning("MQTT not set up because of: {}".format(e))

_mqtt_client = None
_mqtt_connected = Event()
_mqtt_disconnect_warning_logged = False
    
# ============ MQTT ================
def on_mqtt_connect(mqttclient, userdata, flags, rc, prop):
  global _mqtt_disconnect_warning_logged
  if rc == 0:
    _mqtt_connected.set()
    _mqtt_disconnect_warning_logged = False
    logging.info("Connected to MQTT broker")
  else:
    _mqtt_connected.clear()
    logging.error("Error while connecting to MQTT broker: rc={}".format(rc))

def on_mqtt_disconnect(mqttclient, userdata, disconnect_flags, reason_code, properties):
  _mqtt_connected.clear()
  logging.warning("MQTT broker disconnected: rc={}".format(reason_code))
  
def on_mqtt_subscribe(client, userdata, mid, reason_code_list, properties):
  logging.info("MQTT broker subscribed to mid {}".format(mid))

def on_mqtt_message(mqttclient, userdata, message):
  try:
    msg = message.payload.decode("utf-8")
    topic = message.topic.split("/")
    if msg == "online" and userdata:
      gracetime = cfg.get("HASS_BIRTH_GRACETIME", 15)
      logging.info("Received HASS online message. Sending discovery info in {} sec".format(gracetime))
      time.sleep(gracetime) # dirty workaround: hass requires some grace period for being ready to receive discovery info
      userdata.send_discovery_info()
  except Exception as e:
    logging.warning("Error while handling MQTT message: {}".format(str(e)))

def mqtt_start( hass=None ): 
  global _mqtt_client
  try: 
    client = mqttcl.Client(mqttcl.CallbackAPIVersion.VERSION2)
    client.user_data_set(hass) # register home automation instance
    if cfg['MQTT_LOGIN']:
      client.username_pw_set(cfg['MQTT_LOGIN'], cfg['MQTT_PASSWORD']) 
    client.on_connect = on_mqtt_connect
    client.on_disconnect = on_mqtt_disconnect
    client.on_message = on_mqtt_message
    client.on_subscribe = on_mqtt_subscribe
    client.connect(cfg['MQTT_SERVER'], cfg['MQTT_PORT'], keepalive = 60) 
    _mqtt_connected.clear()
    _mqtt_client = client
    client.loop_start()
    if not _mqtt_connected.wait(timeout=10):
      logging.warning("MQTT broker has not confirmed the connection yet; waiting for automatic reconnect")
    if hass:
      client.subscribe(cfg["HASS_BASE_TOPIC"]+"/status", qos=0)
    return client
  except Exception as e:
    logging.warning("Couldn't start MQTT: {}".format(str(e)))
    return None

def mqtt_stop(client):
  global _mqtt_client
  try: 
    client.disconnect()
    client.loop_stop()
    _mqtt_connected.clear()
    if _mqtt_client is client:
      _mqtt_client = None
    logging.info('MQTT server stopped')
  except Exception as e:
    logging.warning("Couldn't stop MQTT: {}".format(str(e)))

def _publish_with_client(client, topic, payload):
  global _mqtt_disconnect_warning_logged
  if client is None or not client.is_connected():
    if not _mqtt_disconnect_warning_logged:
      logging.warning("Skipping MQTT publish while the broker is disconnected")
      _mqtt_disconnect_warning_logged = True
    return False

  try:
    result = client.publish(topic, payload)
    if result.rc != mqttcl.MQTT_ERR_SUCCESS:
      logging.error("Could not queue MQTT message for topic %s: rc=%s", topic, result.rc)
      return False
    return True
  except Exception as e:
    logging.error("Could not publish MQTT message to %s: %s", topic, e)
    return False

def mqtt_publish( topic, payload ):
  if cfg.get('MQTT_DISABLE', False): # Don't do anything - just logg
    logging.info("- {}: {}".format(topic, str(payload)))
  else:  
    logging.debug("- {}: {}".format(topic, str(payload)))
    _publish_with_client(_mqtt_client, topic, payload)
