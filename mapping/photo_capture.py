import cv2
import math
import os
import time
import threading
from datetime import datetime

from suas.config import (
    PHOTO_DIR, PHOTO_ATTITUDE_THRESH, PHOTO_ATTITUDE_TIMEOUT
)
from suas.vehicle.pose import get_pose
from suas.mapping.exif_writer import write_exif_gps
from suas.mapping.scp_sender import SCPSender


class MappingCapture:
    """
    AUTO survey sırasında MISSION_ITEM_REACHED gelince fotoğraf çeker.
    SuasTracker ile paralel çalışır, drone'a hiç komut göndermez.
    """

    def __init__(self, master, camera):
        self.master   = master
        self.camera   = camera
        self._sender  = SCPSender()
        self._running = False
        os.makedirs(PHOTO_DIR, exist_ok=True)

    def start(self):
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()
        print("[MAPPING] Fotoğraf modülü başlatıldı.")

    def stop(self):
        self._running = False

    def _loop(self):
        captured = set()
        while self._running:
            mir = self.master.messages.get('MISSION_ITEM_REACHED', None)
            if mir is None or mir.seq in captured:
                time.sleep(0.1)
                continue

            seq = mir.seq
            captured.add(seq)
            print(f"\n[MAPPING] WP {seq} ulaşıldı → stabilizasyon bekleniyor...")

            if not self._wait_stable():
                print(f"  [MAPPING] WP {seq} stabilize olmadı, yine de çekiliyor.")

            frame = self._get_frame()
            if frame is None:
                print(f"  [MAPPING] WP {seq} frame alınamadı, atlanıyor.")
                continue

            lat, lon, alt, _, _, yaw = get_pose()
            heading = math.degrees(yaw) % 360

            path = self._save(frame, seq, lat, lon, alt, heading)
            self._sender.send(path)

    def _wait_stable(self):
        deadline = time.time() + PHOTO_ATTITUDE_TIMEOUT
        while time.time() < deadline:
            _, _, _, roll, pitch, _ = get_pose()
            r = math.degrees(abs(roll))
            p = math.degrees(abs(pitch))
            if r < PHOTO_ATTITUDE_THRESH and p < PHOTO_ATTITUDE_THRESH:
                print(f"  [MAPPING] Stabil: pitch={p:.1f}° roll={r:.1f}°")
                return True
            time.sleep(0.1)
        return False

    def _get_frame(self):
        ret, frame = self.camera.read()
        return frame if ret else None

    def _save(self, frame, seq, lat, lon, alt, heading):
        ts    = datetime.now()
        fname = f"wp_{seq:03d}_{lat:.6f}_{lon:.6f}.jpg"
        path  = os.path.join(PHOTO_DIR, fname)
        cv2.imwrite(path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        exif_ok = write_exif_gps(path, lat, lon, alt, heading, ts)
        tag = "EXIF" if exif_ok else "no-EXIF"
        print(f"  [MAPPING] Kaydedildi → {fname} [{tag}]  "
              f"({lat:.6f}, {lon:.6f}, {alt:.1f}m)")
        return path
