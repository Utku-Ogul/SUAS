"""
YellowDetector testleri — sadece numpy/cv2 gerektirir, kamera yok.
"""
import unittest
import numpy as np
import cv2
from suas.detection.color_detector import YellowDetector


def _sari_kare(w=640, h=480, cx=320, cy=240, boyut=60):
    """Ortasında sarı dikdörtgen olan BGR kare üretir."""
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    # HSV (25, 200, 200) → sarı, config aralığına giriyor
    yellow_bgr = (0, 200, 230)
    x1, y1 = cx - boyut // 2, cy - boyut // 2
    x2, y2 = cx + boyut // 2, cy + boyut // 2
    frame[y1:y2, x1:x2] = yellow_bgr
    return frame


def _bos_kare(w=640, h=480):
    return np.zeros((h, w, 3), dtype=np.uint8)


class TestYellowDetector(unittest.TestCase):

    def setUp(self):
        self.det = YellowDetector()

    def test_bos_karede_none_doner(self):
        cx, cy, area, mask = self.det.detect(_bos_kare())
        self.assertIsNone(cx)
        self.assertIsNone(cy)
        self.assertEqual(area, 0)

    def test_sari_nesne_algilaniyor(self):
        frame = _sari_kare(cx=320, cy=240, boyut=80)
        cx, cy, area, mask = self.det.detect(frame)
        self.assertIsNotNone(cx)
        self.assertIsNotNone(cy)
        self.assertGreater(area, 0)

    def test_merkez_tahmini_dogru(self):
        frame = _sari_kare(cx=320, cy=240, boyut=80)
        cx, cy, area, mask = self.det.detect(frame)
        self.assertAlmostEqual(cx, 320, delta=10)
        self.assertAlmostEqual(cy, 240, delta=10)

    def test_kucuk_gurultu_algilanmaz(self):
        # MIN_CONTOUR_AREA altında kalacak kadar küçük sarı alan
        frame = _sari_kare(cx=320, cy=240, boyut=5)
        cx, cy, area, _ = self.det.detect(frame)
        self.assertIsNone(cx)

    def test_kenar_nesnesi_reddedilir(self):
        from suas.config import EDGE_MARGIN_PX
        # Nesneyi sol kenara koy
        frame = _sari_kare(cx=EDGE_MARGIN_PX - 5, cy=240, boyut=60)
        cx, cy, area, _ = self.det.detect(frame)
        self.assertIsNone(cx)

    def test_mask_binary(self):
        frame = _sari_kare()
        _, _, _, mask = self.det.detect(frame)
        unique = np.unique(mask)
        for v in unique:
            self.assertIn(v, [0, 255])

    def test_kirmizi_algilanmaz(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[200:280, 280:360] = (0, 0, 200)  # kırmızı BGR
        cx, cy, area, _ = self.det.detect(frame)
        self.assertIsNone(cx)

    def test_mavi_algilanmaz(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[200:280, 280:360] = (200, 0, 0)  # mavi BGR
        cx, cy, area, _ = self.det.detect(frame)
        self.assertIsNone(cx)


if __name__ == '__main__':
    unittest.main()
