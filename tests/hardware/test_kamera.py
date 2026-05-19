"""
A8 kamera donanım testleri (Ethernet RTSP).
Gereksinimler:
  - A8 kamera Jetson'a Ethernet ile bağlı
  - RTSP_URL aşağıda doğru ayarlı olmalı

Çalıştırma:
  python3 -m pytest suas/tests/hardware/test_kamera.py -v -s

  # URL farklıysa ortam değişkeniyle geçersiz kıl:
  RTSP_URL=rtsp://192.168.2.1:8554/stream python3 -m pytest suas/tests/hardware/test_kamera.py -v -s
"""
import os
import time
import unittest
import subprocess

# Ortam değişkeniyle ya da config'den alınabilir
RTSP_URL   = os.environ.get('RTSP_URL', 'rtsp://192.168.144.25:8554/main.264')
CAMERA_IP  = RTSP_URL.split('/')[2].split(':')[0]

FRAME_TIMEOUT = 5.0   # sn — ilk frame için
MIN_WIDTH     = 320
MIN_HEIGHT    = 240


def _kamera_ip_erislebilir():
    """ping ile kameraya ulaşılıyor mu (1 paket, 2sn timeout)."""
    try:
        result = subprocess.run(
            ['ping', '-c', '1', '-W', '2', CAMERA_IP],
            capture_output=True, timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


@unittest.skipUnless(_kamera_ip_erislebilir(), f"Kameraya erişilemiyor: {CAMERA_IP}")
class TestA8Kamera(unittest.TestCase):

    def test_01_rtsp_baglantisi_aciliyor(self):
        """cv2.VideoCapture RTSP URL'ye bağlanabiliyor mu."""
        import cv2
        print(f"\n[HW] RTSP bağlanıyor: {RTSP_URL}")
        cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
        self.assertTrue(cap.isOpened(), f"RTSP açılamadı: {RTSP_URL}")
        print("  OK  RTSP bağlantısı açıldı.")
        cap.release()

    def test_02_frame_geliyor(self):
        """Kameradan gerçek frame alınabiliyor mu."""
        import cv2
        print(f"\n[HW] Frame bekleniyor (max {FRAME_TIMEOUT}sn)...")
        cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
        self.assertTrue(cap.isOpened())

        deadline = time.time() + FRAME_TIMEOUT
        frame = None
        while time.time() < deadline:
            ret, f = cap.read()
            if ret and f is not None:
                frame = f
                break
        cap.release()

        self.assertIsNotNone(frame, f"Frame gelmedi ({FRAME_TIMEOUT}sn içinde)")
        print(f"  OK  Frame boyutu: {frame.shape[1]}x{frame.shape[0]}")

    def test_03_frame_boyutu_makul(self):
        """Frame boyutu minimum beklenen çözünürlükte mi."""
        import cv2
        cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
        self.assertTrue(cap.isOpened())

        frame = None
        deadline = time.time() + FRAME_TIMEOUT
        while time.time() < deadline:
            ret, f = cap.read()
            if ret and f is not None:
                frame = f
                break
        cap.release()

        self.assertIsNotNone(frame)
        h, w = frame.shape[:2]
        self.assertGreaterEqual(w, MIN_WIDTH,  f"Genişlik çok küçük: {w}px")
        self.assertGreaterEqual(h, MIN_HEIGHT, f"Yükseklik çok küçük: {h}px")
        self.assertEqual(len(frame.shape), 3, "Frame 3 kanallı (BGR) olmalı")
        print(f"  OK  {w}x{h}, {frame.shape[2]} kanal")

    def test_04_frame_siyah_degil(self):
        """Kamera lensi kapalı değil — frame tamamen siyah olmamalı."""
        import cv2
        import numpy as np
        cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
        self.assertTrue(cap.isOpened())

        frame = None
        deadline = time.time() + FRAME_TIMEOUT
        while time.time() < deadline:
            ret, f = cap.read()
            if ret and f is not None:
                frame = f
                break
        cap.release()

        self.assertIsNotNone(frame)
        ortalama = float(frame.mean())
        print(f"\n[HW] Frame ortalama parlaklık: {ortalama:.1f}")
        self.assertGreater(ortalama, 1.0, "Frame tamamen siyah — lens kapalı mı?")

    def test_05_rtsp_reader_arabirimi(self):
        """suas.detection.rtsp_reader.RTSPReader ilk frame'i alıyor mu."""
        from suas.detection.rtsp_reader import RTSPReader
        print(f"\n[HW] RTSPReader başlatılıyor...")
        r = RTSPReader(RTSP_URL)
        time.sleep(1.5)  # read loop thread'ine zaman ver

        ret, frame = r.read()
        r.release()

        self.assertTrue(ret, "RTSPReader.read() False döndürdü — frame yok")
        self.assertIsNotNone(frame)
        print(f"  OK  Frame boyutu: {frame.shape[1]}x{frame.shape[0]}")

    def test_06_sari_tespit_calisiyor(self):
        """RTSPReader + YellowDetector birlikte çalışıyor mu (gerçek kamera)."""
        from suas.detection.rtsp_reader import RTSPReader
        from suas.detection.color_detector import YellowDetector

        r   = RTSPReader(RTSP_URL)
        det = YellowDetector()
        time.sleep(1.5)

        ret, frame = r.read()
        r.release()

        self.assertTrue(ret, "Frame alınamadı")
        # Tespit çağrısı exception fırlatmamalı (sarı olmaması normal)
        cx, cy, area, mask = det.detect(frame)
        if cx is not None:
            print(f"\n[HW] Sarı nesne algılandı: merkez=({cx},{cy})  alan={area:.0f}px²")
        else:
            print(f"\n[HW] Sarı nesne yok (normal) — detector exception fırlatmadı")


if __name__ == '__main__':
    unittest.main(verbosity=2)
