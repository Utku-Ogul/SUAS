#!/bin/bash
# MAVProxy'yi OrangeCube için başlatır.
# Hem Jetson scripti (UDP 14550) hem Mission Planner (TCP 5760) bağlanabilir.

DEVICE=${1:-/dev/ttyACM0}
BAUD=${2:-115200}

echo "OrangeCube: $DEVICE @ $BAUD"
echo "Jetson bağlantısı : udpin:localhost:14550"
echo "Mission Planner   : tcpin:0.0.0.0:5760"
echo ""

mavproxy.py \
  --master="$DEVICE" \
  --baudrate="$BAUD" \
  --out=udpin:localhost:14550 \
  --out=tcpin:0.0.0.0:5760 \
  --daemon
