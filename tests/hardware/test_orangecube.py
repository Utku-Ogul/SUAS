"""
Orange Cube donanım testleri.
Gereksinimler:
  - Orange Cube Telem1 → Jetson UART (/dev/ttyTHS1, 57600 baud)
  - Orange Cube'da GPS modülü bağlı ve açık alanda (fix için)
  - ArduPilot çalışıyor olmalı (boot tamamlanmış)

Çalıştırma:
  python3 -m pytest suas/tests/hardware/test_orangecube.py -v -s
"""
import os
import time
import unittest

SERIAL_PORT = '/dev/ttyTHS1'
BAUD_RATE   = 57600

HEARTBEAT_TIMEOUT = 10   # sn — boot sonrası heartbeat için
GPS_TIMEOUT       = 60   # sn — GPS fix için (açık alanda ~30sn)
ATTITUDE_TIMEOUT  = 10   # sn


def _port_acik_mi():
    return os.path.exists(SERIAL_PORT)


@unittest.skipUnless(_port_acik_mi(), f"Donanım yok: {SERIAL_PORT} bulunamadı")
class TestOrangeCubeBaglanti(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from pymavlink import mavutil
        print(f"\n[HW] {SERIAL_PORT} bağlanılıyor ({BAUD_RATE} baud)...")
        cls.master = mavutil.mavlink_connection(
            f'{SERIAL_PORT}',
            baud=BAUD_RATE,
            source_system=255
        )

    @classmethod
    def tearDownClass(cls):
        cls.master.close()
        print("\n[HW] Bağlantı kapatıldı.")

    def test_01_heartbeat_geliyor(self):
        """Orange Cube'dan heartbeat alınabiliyor mu."""
        print(f"\n[HW] Heartbeat bekleniyor (max {HEARTBEAT_TIMEOUT}sn)...")
        msg = self.master.wait_heartbeat(timeout=HEARTBEAT_TIMEOUT)
        self.assertIsNotNone(msg, "Heartbeat gelmedi — kablo/baud kontrol et")
        print(f"  OK  sistem={self.master.target_system} "
              f"bileşen={self.master.target_component} "
              f"autopilot={msg.autopilot} tip={msg.type}")

    def test_02_attitude_mesaji_geliyor(self):
        """IMU verisi (roll/pitch/yaw) MAVLink üzerinden geliyor mu."""
        print(f"\n[HW] ATTITUDE bekleniyor (max {ATTITUDE_TIMEOUT}sn)...")
        msg = self.master.recv_match(
            type='ATTITUDE', blocking=True, timeout=ATTITUDE_TIMEOUT
        )
        self.assertIsNotNone(msg, "ATTITUDE mesajı gelmedi — ArduPilot boot tamamlandı mı?")
        import math
        roll_deg  = math.degrees(msg.roll)
        pitch_deg = math.degrees(msg.pitch)
        yaw_deg   = math.degrees(msg.yaw)
        print(f"  OK  roll={roll_deg:.1f}°  pitch={pitch_deg:.1f}°  yaw={yaw_deg:.1f}°")

        # Drone düz masada duruyorsa roll/pitch küçük olmalı
        self.assertLess(abs(roll_deg),  45.0, "Roll çok büyük — montaj/IMU sorunu?")
        self.assertLess(abs(pitch_deg), 45.0, "Pitch çok büyük — montaj/IMU sorunu?")

    def test_03_gps_fix_var(self):
        """GPS modülü fix aldı mı (açık alanda çalıştırın)."""
        print(f"\n[HW] GPS fix bekleniyor (max {GPS_TIMEOUT}sn, açık alanda olun)...")
        deadline = time.time() + GPS_TIMEOUT
        fix_type = 0
        lat = lon = 0.0

        while time.time() < deadline:
            msg = self.master.recv_match(
                type='GPS_RAW_INT', blocking=True, timeout=2.0
            )
            if msg is None:
                continue
            fix_type = msg.fix_type
            lat = msg.lat / 1e7
            lon = msg.lon / 1e7
            print(f"  GPS fix_type={fix_type}  lat={lat:.6f}  lon={lon:.6f}   ", end='\r')
            if fix_type >= 3:
                break

        print()
        self.assertGreaterEqual(fix_type, 3,
            f"GPS fix yok (fix_type={fix_type}) — anten bağlı mı? Açık alanda mı?")
        self.assertNotEqual(lat, 0.0, "GPS lat=0 — fix henüz yok")
        self.assertNotEqual(lon, 0.0, "GPS lon=0 — fix henüz yok")
        print(f"  OK  fix_type={fix_type}  konum=({lat:.6f}, {lon:.6f})")

    def test_04_global_position_int_geliyor(self):
        """ArduPilot'un fuse edilmiş pozisyon mesajı geliyor mu."""
        print(f"\n[HW] GLOBAL_POSITION_INT bekleniyor...")
        msg = self.master.recv_match(
            type='GLOBAL_POSITION_INT', blocking=True, timeout=ATTITUDE_TIMEOUT
        )
        self.assertIsNotNone(msg, "GLOBAL_POSITION_INT gelmedi")
        lat = msg.lat / 1e7
        lon = msg.lon / 1e7
        alt = msg.relative_alt / 1000.0
        print(f"  OK  lat={lat:.6f}  lon={lon:.6f}  alt={alt:.1f}m")

    def test_05_sys_status_geliyor(self):
        """Sistem durumu (batarya, sensör sağlığı) mesajı geliyor mu."""
        print(f"\n[HW] SYS_STATUS bekleniyor...")
        msg = self.master.recv_match(
            type='SYS_STATUS', blocking=True, timeout=ATTITUDE_TIMEOUT
        )
        self.assertIsNotNone(msg, "SYS_STATUS gelmedi")
        volt = msg.voltage_battery / 1000.0
        print(f"  OK  batarya={volt:.2f}V  yük=%{msg.load / 10:.1f}")
        # Batarya bağlıysa makul aralıkta olmalı, bağlı değilse 0 gelir
        if volt > 0:
            self.assertGreater(volt, 5.0, "Batarya gerilimi çok düşük")

    def test_06_pose_thread_calisir(self):
        """suas.vehicle.pose start_pose_thread çalışıp cache dolduruyor mu."""
        from suas.vehicle.pose import start_pose_thread, get_pose
        start_pose_thread(self.master)
        time.sleep(3.0)  # birkaç mesaj gelmesine izin ver
        lat, lon, alt, roll, pitch, yaw = get_pose()
        print(f"\n[HW] Pose cache: lat={lat:.6f}  lon={lon:.6f}  alt={alt:.1f}m  "
              f"roll={roll:.3f}  pitch={pitch:.3f}  yaw={yaw:.3f}")
        # En az attitude gelmiş olmalı
        import math
        self.assertFalse(
            roll == 0.0 and pitch == 0.0 and yaw == 0.0,
            "Pose cache hâlâ sıfır — ATTITUDE mesajı gelmedi"
        )


if __name__ == '__main__':
    unittest.main(verbosity=2)
