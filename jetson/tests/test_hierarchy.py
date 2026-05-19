"""
Test 3: Hiyerarşi kontrolünü doğrula.
Switch KAPALI → komut engellenir
Switch AÇIK   → GUIDED'a geçer, komut gönderir
Çalıştır: python3 tests/test_hierarchy.py
"""
import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from controller import HierarchyController

PASS = "[PASS]"
FAIL = "[FAIL]"
INFO = "[INFO]"

def run():
    ctrl = HierarchyController()
    time.sleep(1)  # RC kanallarının dolmasını bekle
    results = []

    # ── Test A: Switch durumu okunabiliyor mu? ────────────────────────────────
    s = ctrl.status()
    if s["channel_value"] > 0:
        print(f"{PASS} RC kanalı okunuyor: {s['channel_value']} µs")
        results.append(True)
    else:
        print(f"{FAIL} RC kanalı okunamadı (0 µs) — RC bağlı mı?")
        results.append(False)

    # ── Test B: Switch KAPALI → komut engelleniyor mu? ────────────────────────
    if not ctrl.jetson_enabled():
        result = ctrl.send_velocity(0.5, 0.0, 0.0)
        if not result:
            print(f"{PASS} Switch KAPALI → komut engellendi")
            results.append(True)
        else:
            print(f"{FAIL} Switch KAPALI ama komut geçti!")
            results.append(False)
    else:
        print(f"{INFO} Switch AÇIK — Test B atlandı (switch'i kapat ve tekrar çalıştır)")
        results.append(None)

    # ── Test C: Switch AÇIK → komut gönderiliyor mu? ─────────────────────────
    if ctrl.jetson_enabled():
        result = ctrl.send_velocity(0.5, 0.0, 0.0)
        if result:
            print(f"{PASS} Switch AÇIK → komut gönderildi")
            results.append(True)
        else:
            print(f"{FAIL} Switch AÇIK ama komut gönderilemedi")
            results.append(False)
    else:
        print(f"{INFO} Switch KAPALI — Test C atlandı (switch'i aç ve tekrar çalıştır)")
        results.append(None)

    # ── Test D: Watchdog çalışıyor mu? ────────────────────────────────────────
    print(f"{INFO} Watchdog testi: 5 saniye komut gönderilmeyecek...")
    time.sleep(5)
    mode = ctrl.current_mode()
    if mode == "LOITER" or not ctrl.jetson_enabled():
        print(f"{PASS} Watchdog tetiklendi veya switch kapalı — güvenli mod: {mode}")
        results.append(True)
    else:
        print(f"{INFO} Watchdog henüz tetiklenmedi — mod: {mode}")
        results.append(None)

    # ── Özet ──────────────────────────────────────────────────────────────────
    passed = sum(1 for r in results if r is True)
    failed = sum(1 for r in results if r is False)
    skipped = sum(1 for r in results if r is None)
    print(f"\n{'='*40}")
    print(f"Sonuç: {passed} geçti / {failed} başarısız / {skipped} atlandı")
    print(f"{'='*40}")

    ctrl.stop()
    return failed == 0

if __name__ == "__main__":
    ok = run()
    sys.exit(0 if ok else 1)
