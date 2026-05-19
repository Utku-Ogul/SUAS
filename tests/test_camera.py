"""
RTSPReader testleri — cv2.VideoCapture mock'lanır, gerçek kamera gerekmez.
"""
import unittest
from unittest.mock import patch, MagicMock
import numpy as np


class TestRTSPReader(unittest.TestCase):

    def _make_mock_cap(self, opened=True, frame=None):
        cap = MagicMock()
        cap.isOpened.return_value = opened
        if frame is None:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cap.read.return_value = (True, frame)
        return cap

    @patch('cv2.VideoCapture')
    def test_basarili_baglanti(self, mock_cap_cls):
        mock_cap_cls.return_value = self._make_mock_cap(opened=True)
        from suas.detection.rtsp_reader import RTSPReader
        r = RTSPReader('rtsp://192.168.144.25:8554/main.264')
        r.release()

    @patch('cv2.VideoCapture')
    def test_bagli_degilse_exception(self, mock_cap_cls):
        mock_cap_cls.return_value = self._make_mock_cap(opened=False)
        from suas.detection.rtsp_reader import RTSPReader
        with self.assertRaises(RuntimeError):
            RTSPReader('rtsp://192.168.144.25:8554/main.264')

    @patch('cv2.VideoCapture')
    def test_read_arayuzu_uyumlu(self, mock_cap_cls):
        # GStreamerUDPReader ile aynı arayüz: (bool, frame) döner
        frame = np.ones((480, 640, 3), dtype=np.uint8) * 128
        mock_cap_cls.return_value = self._make_mock_cap(frame=frame)
        from suas.detection.rtsp_reader import RTSPReader
        import time
        r = RTSPReader('rtsp://192.168.144.25:8554/main.264')
        time.sleep(0.1)  # read loop thread'ine zaman ver
        ret, f = r.read()
        r.release()
        self.assertIsInstance(ret, bool)
        if ret:
            self.assertEqual(f.shape, (480, 640, 3))

    @patch('cv2.VideoCapture')
    def test_release_cagrilabilir(self, mock_cap_cls):
        mock_cap_cls.return_value = self._make_mock_cap()
        from suas.detection.rtsp_reader import RTSPReader
        r = RTSPReader('rtsp://192.168.144.25:8554/main.264')
        r.release()  # exception fırlatmamalı

    @patch('cv2.VideoCapture')
    def test_ilk_frame_gelmeden_read_false(self, mock_cap_cls):
        cap = MagicMock()
        cap.isOpened.return_value = True
        cap.read.return_value = (False, None)  # frame yok
        mock_cap_cls.return_value = cap
        from suas.detection.rtsp_reader import RTSPReader
        r = RTSPReader('rtsp://192.168.144.25:8554/main.264')
        ret, f = r.read()
        r.release()
        self.assertFalse(ret)
        self.assertIsNone(f)


if __name__ == '__main__':
    unittest.main()
