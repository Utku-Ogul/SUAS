#!/bin/bash
# Jetson'da bir kere çalıştır, her şeyi kurar.

set -e
echo "=== Kurulum başlıyor ==="

# Bağımlılıklar
sudo apt update -q
sudo apt install -y python3-pip mavproxy

pip3 install pymavlink

# Log klasörü
mkdir -p logs

# Script izinleri
chmod +x start_mavproxy.sh run_tests.sh

echo ""
echo "=== Kurulum tamamlandı ==="
echo ""
echo "Sıradaki adımlar:"
echo "  1. ./start_mavproxy.sh          (MAVProxy başlat)"
echo "  2. ./run_tests.sh               (testleri çalıştır)"
