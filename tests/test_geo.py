"""
pixel_to_gps() testleri — MAVLink/kamera gerektirmez.
"""
import math
import unittest
from suas.navigation.geo import pixel_to_gps


class TestPixelToGps(unittest.TestCase):

    def test_nadir_merkez_pixel_ayni_konum(self):
        # Kamera tam aşağı bakıyor, piksel merkezdeyse drone konumu döner
        lat, lon = pixel_to_gps(
            lat=39.0, lon=32.0, alt=20.0,
            roll=0.0, pitch=0.0, yaw=0.0,
            px=320, py=240, fw=640, fh=480
        )
        self.assertAlmostEqual(lat, 39.0, places=4)
        self.assertAlmostEqual(lon, 32.0, places=4)

    def test_dusuk_irtifa_none_doner(self):
        lat, lon = pixel_to_gps(
            lat=39.0, lon=32.0, alt=0.3,
            roll=0.0, pitch=0.0, yaw=0.0,
            px=320, py=240, fw=640, fh=480
        )
        self.assertIsNone(lat)
        self.assertIsNone(lon)

    def test_kuzey_pikseli_lat_artar(self):
        # Görüntünün üstü (py < merkez) → kuzeye offset
        lat, lon = pixel_to_gps(
            lat=39.0, lon=32.0, alt=20.0,
            roll=0.0, pitch=0.0, yaw=0.0,
            px=320, py=100, fw=640, fh=480  # piksel yukarıda
        )
        self.assertGreater(lat, 39.0)

    def test_dogu_pikseli_lon_artar(self):
        # Görüntünün sağı (px > merkez) → doğuya offset
        lat, lon = pixel_to_gps(
            lat=39.0, lon=32.0, alt=20.0,
            roll=0.0, pitch=0.0, yaw=0.0,
            px=500, py=240, fw=640, fh=480
        )
        self.assertGreater(lon, 32.0)

    def test_irtifa_arttikca_offset_artar(self):
        # Aynı piksel, daha yüksek irtifa → daha büyük GPS farkı
        lat20, lon20 = pixel_to_gps(
            lat=39.0, lon=32.0, alt=20.0,
            roll=0.0, pitch=0.0, yaw=0.0,
            px=500, py=240, fw=640, fh=480
        )
        lat40, lon40 = pixel_to_gps(
            lat=39.0, lon=32.0, alt=40.0,
            roll=0.0, pitch=0.0, yaw=0.0,
            px=500, py=240, fw=640, fh=480
        )
        self.assertGreater(abs(lon40 - 32.0), abs(lon20 - 32.0))

    def test_yaw_90_derece(self):
        # Yaw 90° (doğuya bakan) → kuzeydeki piksel doğuya gider
        lat, lon = pixel_to_gps(
            lat=39.0, lon=32.0, alt=20.0,
            roll=0.0, pitch=0.0, yaw=math.pi / 2,
            px=320, py=100, fw=640, fh=480
        )
        # Yaw 90°'de kuzey offset → doğu yönüne döner
        self.assertGreater(lon, 32.0)


if __name__ == '__main__':
    unittest.main()
