"""
Test 2: RC kanallarını oku ve switch durumunu göster.
RC vericini aç/kapat ve kanal 7 değerinin değiştiğini doğrula.
Çalıştır: python3 tests/test_rc.py
"""
import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pymavlink import mavutil
from config.settings import MAVPROXY_UDP, JETSON_ENABLE_CHANNEL, SWITCH_ON_THRESHOLD

def test_rc():
    print(f"[TEST] RC kanalları izleniyor (Ctrl+C ile durdur)\n")
    conn = mavutil.mavlink_connection(MAVPROXY_UDP)
    conn.wait_heartbeat(timeout=5)

    print(f"{'Kanal ':>8} {'Değer':>8}   {'Switch Durumu'}")
    print("-" * 40)

    try:
        while True:
            msg = conn.recv_match(type="RC_CHANNELS", blocking=True, timeout=2.0)
            if msg:
                val = getattr(msg, f"chan{JETSON_ENABLE_CHANNEL}_raw", 0)
                status = "AÇIK ✓" if val > SWITCH_ON_THRESHOLD else "KAPALI ✗"
                print(f"  Kanal {JETSON_ENABLE_CHANNEL:>2}   {val:>6} µs   {status}", end="\r")
            else:
                print("RC mesajı alınamadı — RC bağlı mı?        ", end="\r")
            time.sleep(0.2)
    except KeyboardInterrupt:
        print("\n[TEST] Durduruldu.")

if __name__ == "__main__":
    test_rc()
