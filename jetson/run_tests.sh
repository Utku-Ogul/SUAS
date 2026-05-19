#!/bin/bash
# Tüm testleri sırayla çalıştırır.
# Kullanım: ./run_tests.sh

set -e
cd "$(dirname "$0")"

echo "========================================"
echo "  Hiyerarşi Test Paketi"
echo "========================================"
echo ""

echo ">>> Test 1: Bağlantı"
python3 tests/test_connection.py
echo ""

echo ">>> Test 2: RC Kanalları (10 saniye izle, Ctrl+C ile geç)"
timeout 10 python3 tests/test_rc.py || true
echo ""

echo ">>> Test 3: Hiyerarşi Kontrolü"
python3 tests/test_hierarchy.py
echo ""

echo "Tüm testler tamamlandı. Log: logs/controller.log"
