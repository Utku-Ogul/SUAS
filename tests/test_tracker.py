"""
SuasTracker yardımcı metot testleri — MAVLink/kamera gerektirmez.
"""
import math
import unittest
from unittest.mock import MagicMock, patch
from suas.tracker import SuasTracker


def _make_tracker():
    master   = MagicMock()
    camera   = MagicMock()
    detector = MagicMock()
    with patch('suas.tracker.IBVSController'):
        return SuasTracker(master, camera, detector)


class TestIsCentered(unittest.TestCase):

    def setUp(self):
        self.t = _make_tracker()

    def test_tam_merkez(self):
        self.assertTrue(self.t._is_centered(0, 0))

    def test_tolerans_sinirinda(self):
        from suas.config import CENTER_TOL_PX
        self.assertTrue(self.t._is_centered(CENTER_TOL_PX, CENTER_TOL_PX))

    def test_tolerans_disinda(self):
        from suas.config import CENTER_TOL_PX
        self.assertFalse(self.t._is_centered(CENTER_TOL_PX + 1, 0))
        self.assertFalse(self.t._is_centered(0, CENTER_TOL_PX + 1))

    def test_negatif_hata(self):
        self.assertTrue(self.t._is_centered(-5, -5))


class TestComputeTargetGps(unittest.TestCase):

    def setUp(self):
        self.t = _make_tracker()

    def test_temiz_ornekler_ortalama(self):
        self.t._gps_samples = [
            (39.001, 32.001),
            (39.002, 32.002),
            (39.003, 32.003),
        ]
        lat, lon = self.t._compute_target_gps()
        self.assertAlmostEqual(lat, 39.002, places=5)
        self.assertAlmostEqual(lon, 32.002, places=5)

    def test_outlier_atilir(self):
        # 4 normal örnek + 1 çok uzak outlier
        self.t._gps_samples = [
            (39.000, 32.000),
            (39.001, 32.001),
            (39.000, 32.001),
            (39.001, 32.000),
            (40.000, 33.000),  # belirgin outlier
        ]
        lat, lon = self.t._compute_target_gps()
        # Outlier atılınca sonuç 39.0~39.001 civarında olmalı
        self.assertLess(lat, 39.01)
        self.assertLess(lon, 32.01)

    def test_tek_ornekle_calismaz_fallback(self):
        # 3'ten az temiz örnek → ham örneklere döner
        self.t._gps_samples = [
            (39.001, 32.001),
            (39.999, 32.999),  # outlier — ama 2 örnek var, 2 < 3 → fallback
        ]
        lat, lon = self.t._compute_target_gps()
        self.assertIsNotNone(lat)
        self.assertIsNotNone(lon)

    def test_ayni_nokta_coklu_ornek(self):
        samples = [(39.123456, 32.654321)] * 10
        self.t._gps_samples = samples
        lat, lon = self.t._compute_target_gps()
        self.assertAlmostEqual(lat, 39.123456, places=6)
        self.assertAlmostEqual(lon, 32.654321, places=6)


class TestTrackerBaslangicDurumu(unittest.TestCase):

    def test_baslangic_state_waiting_auto(self):
        t = _make_tracker()
        self.assertEqual(t.state, 'WAITING_AUTO')

    def test_baslangic_hedef_yok(self):
        t = _make_tracker()
        self.assertIsNone(t._target_lat)
        self.assertIsNone(t._target_lon)

    def test_baslangic_sayaclar_sifir(self):
        t = _make_tracker()
        self.assertEqual(t._centered_count, 0)
        self.assertEqual(t._lost_count, 0)


if __name__ == '__main__':
    unittest.main()
