"""
Test 1: OrangeCube bağlantısını doğrula.
Çalıştır: python3 tests/test_connection.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pymavlink import mavutil
from config.settings import MAVPROXY_UDP

def test_connection():
    print(f"[TEST] Bağlanılıyor: {MAVPROXY_UDP}")
    try:
        conn = mavutil.mavlink_connection(MAVPROXY_UDP)
        conn.wait_heartbeat(timeout=5)
        mode = mavutil.mode_string_v10(
            conn.recv_match(type="HEARTBEAT", blocking=True, timeout=3)
        )
        print(f"[PASS] Heartbeat alındı — Sistem:{conn.target_system} | Mod:{mode}")
        return True
    except Exception as e:
        print(f"[FAIL] Bağlantı hatası: {e}")
        return False

if __name__ == "__main__":
    ok = test_connection()
    sys.exit(0 if ok else 1)
