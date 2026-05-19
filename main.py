#!/usr/bin/env python3
"""
SUAS Otonom Sistem — Giriş Noktası

Kullanım:
  # Simülasyon (GStreamer UDP)
  python3 -m suas.main --connect udpin:0.0.0.0:14560 --camera udp:5601

  # Jetson (Orange Cube Telem1 + A8 RTSP)
  python3 -m suas.main --connect /dev/ttyTHS1,57600 --camera rtsp://192.168.144.25:8554/main.264

  python3 -m suas.main --no-mapping   (sadece hedef takip)
"""

import argparse

from suas.vehicle.connection import connect_vehicle
from suas.vehicle.pose import start_pose_thread
from suas.detection.yolo_detector import YoloDetector
from suas.mapping.photo_capture import MappingCapture
from suas.tracker import SuasTracker


def _init_camera(camera_arg):
    if camera_arg.startswith('rtsp://'):
        from suas.detection.rtsp_reader import RTSPReader
        return RTSPReader(camera_arg)

    if camera_arg.startswith('udp:'):
        from suas.detection.gstreamer_reader import GStreamerUDPReader, GST_AVAILABLE
        if not GST_AVAILABLE:
            raise RuntimeError("[KAMERA] HATA: GStreamer Python bindings bulunamadı!")
        port = int(camera_arg.split(':')[1])
        return GStreamerUDPReader(port=port)

    raise ValueError(f"[KAMERA] HATA: Bilinmeyen kamera formatı: {camera_arg}")


def main():
    parser = argparse.ArgumentParser(description='SUAS Otonom Sistem')
    parser.add_argument('--connect', default='udpin:0.0.0.0:14560',
                        help='MAVLink bağlantı stringi\n'
                             '  Simülasyon : udpin:0.0.0.0:14560\n'
                             '  Jetson UART: /dev/ttyTHS1,57600')
    parser.add_argument('--camera', default='udp:5601',
                        help='Kamera kaynağı\n'
                             '  Simülasyon: udp:5601\n'
                             '  Jetson A8 : rtsp://192.168.144.25:8554/main.264')
    parser.add_argument('--no-mapping', action='store_true',
                        help='Mapping modülünü devre dışı bırak')
    args = parser.parse_args()

    camera = _init_camera(args.camera)

    master = connect_vehicle(args.connect)
    start_pose_thread(master)

    # Mapping ve tracker paralel başlar — ikisi de drone'a komut göndermez
    # (tracker sadece tespit + GPS_GOTO/IBVS aşamalarında komut gönderir)
    if not args.no_mapping:
        mapping = MappingCapture(master, camera)
        mapping.start()

    detector = YoloDetector()
    tracker  = SuasTracker(master, camera, detector)

    try:
        tracker.run()
    finally:
        if not args.no_mapping:
            mapping.stop()
        master.close()


if __name__ == '__main__':
    main()
