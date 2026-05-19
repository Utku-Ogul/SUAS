"""
IBVSController testleri — MAVLink/kamera gerektirmez.
get_pose ve send_ned_velocity mock'lanır.
"""
import math
import unittest
from unittest.mock import patch, MagicMock
from suas.navigation.ibvs import IBVSController


def _make_master():
    m = MagicMock()
    m.target_system    = 1
    m.target_component = 1
    return m


class TestIBVSController(unittest.TestCase):

    def setUp(self):
        self.ctrl = IBVSController()

    def test_reset_sifirlar(self):
        self.ctrl._filt_err = (5.0, 5.0)
        self.ctrl._int_err  = (1.0, 1.0)
        self.ctrl.reset()
        self.assertEqual(self.ctrl._filt_err, (0.0, 0.0))
        self.assertEqual(self.ctrl._int_err,  (0.0, 0.0))

    @patch('suas.navigation.ibvs.send_ned_velocity')
    @patch('suas.navigation.ibvs.get_pose', return_value=(0, 0, 20, 0, 0, 0.0))
    def test_merkez_piksel_sifir_hiz(self, mock_pose, mock_vel):
        # Hedef tam merkezde → hız sıfıra yakın olmalı
        master = _make_master()
        ex, ey = self.ctrl.step(master, cx=320, cy=240, fw=640, fh=480)
        self.assertEqual(ex, 0)
        self.assertEqual(ey, 0)
        vx, vy = mock_vel.call_args[0][1], mock_vel.call_args[0][2]
        self.assertAlmostEqual(vx, 0.0, places=5)
        self.assertAlmostEqual(vy, 0.0, places=5)

    @patch('suas.navigation.ibvs.send_ned_velocity')
    @patch('suas.navigation.ibvs.get_pose', return_value=(0, 0, 20, 0, 0, 0.0))
    def test_max_vel_asimaz(self, mock_pose, mock_vel):
        from suas.config import MAX_VEL
        master = _make_master()
        # Çok büyük hata ver
        self.ctrl.step(master, cx=639, cy=479, fw=640, fh=480)
        vx, vy = mock_vel.call_args[0][1], mock_vel.call_args[0][2]
        speed = math.sqrt(vx**2 + vy**2)
        self.assertLessEqual(speed, MAX_VEL + 1e-6)

    @patch('suas.navigation.ibvs.send_ned_velocity')
    @patch('suas.navigation.ibvs.get_pose', return_value=(0, 0, 20, 0, 0, 0.0))
    def test_sag_hedef_pozitif_vy(self, mock_pose, mock_vel):
        # Hedef sağda (cx > merkez) → vy pozitif olmalı (doğuya)
        master = _make_master()
        self.ctrl.step(master, cx=400, cy=240, fw=640, fh=480)
        vy = mock_vel.call_args[0][2]
        self.assertGreater(vy, 0.0)

    @patch('suas.navigation.ibvs.send_ned_velocity')
    @patch('suas.navigation.ibvs.get_pose', return_value=(0, 0, 20, 0, 0, 0.0))
    def test_ust_hedef_pozitif_vx(self, mock_pose, mock_vel):
        # Hedef yukarıda (cy < merkez) → vx pozitif olmalı (kuzeye)
        master = _make_master()
        self.ctrl.step(master, cx=320, cy=100, fw=640, fh=480)
        vx = mock_vel.call_args[0][1]
        self.assertGreater(vx, 0.0)

    @patch('suas.navigation.ibvs.send_ned_velocity')
    @patch('suas.navigation.ibvs.get_pose', return_value=(0, 0, 20, 0, 0, math.pi / 2))
    def test_yaw_90_ned_donusum(self, mock_pose, mock_vel):
        # Yaw 90° → body x → NED y'ye dönüşmeli
        master = _make_master()
        self.ctrl.step(master, cx=320, cy=100, fw=640, fh=480)
        vx, vy = mock_vel.call_args[0][1], mock_vel.call_args[0][2]
        # Yaw 90°'de kuzey body komutu → NED doğu'ya gider
        self.assertGreater(abs(vy), abs(vx))

    @patch('suas.navigation.ibvs.send_ned_velocity')
    @patch('suas.navigation.ibvs.get_pose', return_value=(0, 0, 20, 0, 0, 0.0))
    def test_slow_zone_kucuk_hata(self, mock_pose, mock_vel):
        from suas.config import MAX_VEL, SLOW_ZONE_PX
        master = _make_master()
        # Küçük hata → slow zone'da ölçeklenmeli, tam MAX_VEL'den az
        self.ctrl.step(master, cx=325, cy=240, fw=640, fh=480)
        vx, vy = mock_vel.call_args[0][1], mock_vel.call_args[0][2]
        speed = math.sqrt(vx**2 + vy**2)
        self.assertLess(speed, MAX_VEL)


if __name__ == '__main__':
    unittest.main()
