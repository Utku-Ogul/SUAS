"""
Kamera + Orange Cube birlikte entegrasyon testi.
Her iki donanım da bağlı olmalı.

Çalıştırma:
  python3 -m pytest suas/tests/hardware/test_entegrasyon.py -v -s
"""
import os
import time
import subprocess
import unittest

SERIAL_PORT = '/dev/ttyTHS1'
BAUD_RATE   = 57600
RTSP_URL    = os.environ.get('RTSP_URL', 'rtsp://192.168.144.25:8554/main.264')
CAMERA_IP   = RTSP_URL.split('/')[2].split(':')[0]


def _port_var():
    return os.path.exists(SERIAL_PORT)


def _kamera_var():
    try:
        r = subprocess.run(['ping', '-c', '1', '-W', '2', CAMERA_IP],
                           capture_output=True, timeout=5)
        return r.returncode == 0
    except Exception:
        return False


@unittest.skipUnless(_port_var() and _kamera_var(),
                     "Her iki donanım da bağlı olmalı (Orange Cube + A8 kamera)")
class TestEntegrasyon(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from pymavlink import mavutil
        from suas.detection.rtsp_reader import RTSPReader
        from suas.vehicle.pose import start_pose_thread

        print(f"\n[ENT] Orange Cube bağlanıyor...")
        cls.master = mavutil.mavlink_connection(SERIAL_PORT, baud=BAUD_RATE,
                                                source_system=255)
        cls.master.wait_heartbeat(timeout=10)
        start_pose_thread(cls.master)
        print(f"  OK  MAVLink hazır, sistem={cls.master.target_system}")

        print(f"[ENT] Kamera başlatılıyor...")
        cls.camera = RTSPReader(RTSP_URL)
        time.sleep(1.5)
        print(f"  OK  RTSPReader hazır")

    @classmethod
    def tearDownClass(cls):
        cls.camera.release()
        cls.master.close()

    def test_01_kamera_ve_mavlink_ayni_anda_calisir(self):
        """Her iki kaynak eş zamanlı veri üretiyor mu."""
        from suas.vehicle.pose import get_pose

        ret, frame = self.camera.read()
        lat, lon, alt, roll, pitch, yaw = get_pose()

        self.assertTrue(ret, "Kameradan frame gelmedi")
        self.assertIsNotNone(frame)
        # Pose thread en az attitude almış olmalı (yaw 0'dan farklı olabilir)
        print(f"\n[ENT] Frame: {frame.shape[1]}x{frame.shape[0]}  "
              f"| Pose: lat={lat:.5f} lon={lon:.5f} alt={alt:.1f}m")

    def test_02_detector_mavlink_birlikte(self):
        """YellowDetector + get_pose birlikte çağrılabiliyor mu (pixel_to_gps akışı)."""
        from suas.detection.color_detector import YellowDetector
        from suas.vehicle.pose import get_pose
        from suas.navigation.geo import pixel_to_gps

        det = YellowDetector()
        ret, frame = self.camera.read()
        self.assertTrue(ret)

        h, w = frame.shape[:2]
        cx, cy, area, _ = det.detect(frame)

        lat, lon, alt, roll, pitch, yaw = get_pose()

        if cx is not None and alt > 1.0:
            tlat, tlon = pixel_to_gps(lat, lon, alt, roll, pitch, yaw, cx, cy, w, h)
            print(f"\n[ENT] Sarı tespit edildi → hedef GPS: ({tlat:.6f}, {tlon:.6f})")
        else:
            print(f"\n[ENT] Sarı yok ya da irtifa düşük (alt={alt:.1f}m) — pipeline hata vermedi")

    def test_03_seri_port_izin_sorunu_yok(self):
        """Jetson'da /dev/ttyTHS1 okuma/yazma izni var mı."""
        self.assertTrue(os.access(SERIAL_PORT, os.R_OK | os.W_OK),
                        f"{SERIAL_PORT} okuma/yazma izni yok — "
                        f"'sudo usermod -a -G dialout $USER' çalıştır")


if __name__ == '__main__':
    unittest.main(verbosity=2)
