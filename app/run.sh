#!/bin/sh
set -eu

# Home Assistant Supervisor stores app options in /data/options.json.
cd /data
python3 /usr/local/bin/mtec-render-config
exec mtec_mqtt
