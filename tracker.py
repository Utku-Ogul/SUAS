import cv2
import math
import time
import threading

from suas.config import (
    DETECT_CONFIRM_SEC, CENTER_TOL_PX, CENTER_FRAMES,
    LOST_LIMIT, CTRL_DT, GPS_SETTLE_SEC,
)
from suas.vehicle.pose import get_pose
from suas.vehicle.control import get_mode, set_mode, send_global_goto, stop_vehicle
from suas.navigation.geo import pixel_to_gps
from suas.navigation.ibvs import IBVSController
from suas.utils.logger import save_log


class SuasTracker:

    def __init__(self, master, camera, detector):
        self.master   = master
        self.camera   = camera
        self.detector = detector
        self.ibvs     = IBVSController()

        self.state    = 'WAITING_AUTO'
        self._running = False

        self._lock       = threading.Lock()
        self._det        = (None, None, 0, 640, 480)
        self._last_frame = None

        self._centered_count = 0
        self._lost_count     = 0
        self._confirm_start  = None
        self._gps_samples    = []
        self._frame_count    = 0
        self._last_det       = (None, None, 0, None)  # son YOLO sonucu

        self._target_lat  = None
        self._target_lon  = None
        self._gps_start   = None
        self._settle_start = None

    # ── Kamera thread ─────────────────────────────────────────────────────────

    def _camera_loop(self):
        no_frame = 0
        while self._running:
            ret, frame = self.camera.read()
            if not ret or frame is None:
                no_frame += 1
                if no_frame % 50 == 1:
                    print(f"[KAMERA] Frame gelmiyor ({no_frame}), camera_stream.py çalışıyor mu?")
                time.sleep(0.1)
                continue
            no_frame = 0

            h, w = frame.shape[:2]
            self._frame_count += 1

            # Her 3 frame'de bir YOLO çalıştır, arada son sonucu kullan
            if self._frame_count % 3 == 0:
                cx, cy, area, mask = self.detector.detect(frame)
                self._last_det = (cx, cy, area, mask)
            else:
                cx, cy, area, mask = self._last_det

            with self._lock:
                self._det        = (cx, cy, area, w, h)
                self._last_frame = frame.copy()

            self._draw(frame, cx, cy, area, mask)

    def _draw(self, frame, cx, cy, area, mask=None):
        h, w = frame.shape[:2]
        ic, jc = w // 2, h // 2
        cv2.drawMarker(frame, (ic, jc), (255, 255, 255), cv2.MARKER_CROSS, 20, 2)

        state_color = {
            'WAITING_AUTO': (200, 200, 0),
            'MONITORING':   (0, 200, 255),
            'TARGET_SAVED': (0, 255, 200),
            'GPS_GOTO':     (0, 165, 255),
            'IBVS':         (0, 255, 0),
            'LOGGING':      (255, 255, 0),
            'RETURNING':    (200, 0, 200),
            'HOVERING':     (0, 255, 128),
        }.get(self.state, (255, 255, 255))

        if cx is not None:
            cv2.circle(frame, (cx, cy), 8, (0, 255, 255), -1)
            cv2.line(frame, (ic, jc), (cx, cy), (0, 200, 255), 2)
            ex = cx - ic
            ey = cy - jc
            cv2.putText(frame, f'[{self.state}]  alan:{int(area)}px',
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, state_color, 2)
            cv2.putText(frame, f'Hata X:{ex:+d}  Y:{ey:+d}',
                        (10, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.65, state_color, 2)
        else:
            cv2.putText(frame, f'[{self.state}]  hedef YOK',
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 255), 2)

        cv2.imshow('SUAS Tracker', frame)
        cv2.waitKey(1)

    def _get_det(self):
        with self._lock:
            return self._det

    def _get_frame(self):
        with self._lock:
            return self._last_frame.copy() if self._last_frame is not None else None

    def _reset_pid(self):
        self.ibvs.reset()
        self._centered_count = 0
        self._settle_start   = None

    def _is_centered(self, ex, ey):
        return abs(ex) <= CENTER_TOL_PX and abs(ey) <= CENTER_TOL_PX

    def _return_to_auto(self):
        stop_vehicle(self.master)
        time.sleep(0.2)
        set_mode(self.master, 'AUTO')
        self.state = 'RETURNING'

    # ── State machine ─────────────────────────────────────────────────────────

    def run(self):
        self._running = True
        threading.Thread(target=self._camera_loop, daemon=True).start()
        print("[SUAS] Başlatıldı. Drone'un AUTO modda olması bekleniyor...")

        try:
            while True:
                cx, cy, area, fw, fh = self._get_det()

                # ── WAITING_AUTO ──────────────────────────────────────────────
                if self.state == 'WAITING_AUTO':
                    self.master.recv_match(blocking=False)
                    mode = get_mode(self.master)
                    if mode == 'AUTO':
                        print("[SUAS] AUTO mod algılandı → MONITORING başlıyor")
                        self._confirm_start = None
                        self.state = 'MONITORING'
                    else:
                        print(f"  Bekleniyor... (mevcut mod: {mode})   ", end='\r')

                # ── Mod kontrolü ──────────────────────────────────────────────
                if self.state in ('MONITORING', 'TARGET_SAVED', 'GPS_GOTO', 'IBVS', 'LOGGING'):
                    self.master.recv_match(blocking=False)
                    mode = get_mode(self.master)

                    if self.state == 'MONITORING' and mode != 'AUTO':
                        print(f"\n[SUAS] Mod değişti: {mode} → WAITING_AUTO")
                        self._confirm_start = None
                        self.state = 'WAITING_AUTO'

                    elif self.state == 'TARGET_SAVED' and mode not in ('AUTO', 'GUIDED'):
                        print(f"\n[SUAS] Mod değişti: {mode} → görev iptal, WAITING_AUTO")
                        self._target_lat = None
                        self._target_lon = None
                        self.state = 'WAITING_AUTO'

                    elif self.state in ('GPS_GOTO', 'IBVS', 'LOGGING') and mode not in ('AUTO', 'GUIDED'):
                        print(f"\n[SUAS] Mod değişti: {mode} → görev iptal, WAITING_AUTO")
                        stop_vehicle(self.master)
                        self._confirm_start = None
                        self._lost_count    = 0
                        self.state = 'WAITING_AUTO'

                # ── MONITORING ────────────────────────────────────────────────
                if self.state == 'MONITORING':
                    if cx is not None:
                        if self._confirm_start is None:
                            self._confirm_start = time.time()
                            self._gps_samples   = []

                        elapsed   = time.time() - self._confirm_start
                        remaining = max(0, DETECT_CONFIRM_SEC - elapsed)
                        print(f"  [MONITORING] Hedef görüldü {elapsed:.1f}s / {DETECT_CONFIRM_SEC}s "
                              f"(kalan {remaining:.1f}s)   ", end='\r')

                        lat, lon, alt, roll, pitch, yaw = get_pose()
                        if lat != 0.0 and alt >= 5.0:
                            tlat, tlon = pixel_to_gps(lat, lon, alt, roll, pitch, yaw, cx, cy, fw, fh)
                            if tlat is not None:
                                self._gps_samples.append((tlat, tlon))

                        if elapsed >= DETECT_CONFIRM_SEC:
                            lat, lon, alt, _, _, yaw = get_pose()
                            print(f"\n[SUAS] Pose: lat={lat:.6f} lon={lon:.6f} "
                                  f"alt={alt:.1f}m yaw={math.degrees(yaw):.1f}°")

                            if lat == 0.0 and lon == 0.0:
                                print("[SUAS] UYARI: Pose verisi henüz gelmedi, bekleniyor...")
                                self._confirm_start = None
                                self._gps_samples   = []
                            elif alt < 5.0:
                                print(f"[SUAS] UYARI: İrtifa çok düşük ({alt:.1f}m), bekleniyor...")
                                self._confirm_start = None
                                self._gps_samples   = []
                            elif len(self._gps_samples) < 3:
                                print("[SUAS] UYARI: Yeterli GPS örneği yok, tekrar deneniyor...")
                                self._confirm_start = None
                                self._gps_samples   = []
                            else:
                                tlat, tlon = self._compute_target_gps()
                                print(f"[SUAS] ONAYLANDI! Hedef GPS → {tlat:.7f}, {tlon:.7f}")
                                print(f"[SUAS] Mission tamamlanınca hedefe gidilecek.")
                                self._target_lat    = tlat
                                self._target_lon    = tlon
                                self._confirm_start = None
                                self._gps_samples   = []
                                self.state = 'TARGET_SAVED'
                    else:
                        if self._confirm_start is not None:
                            print(f"\n[SUAS] Hedef kayboldu, sayaç sıfırlandı.")
                        self._confirm_start = None
                        self._gps_samples   = []

                # ── TARGET_SAVED ──────────────────────────────────────────────
                if self.state == 'TARGET_SAVED':
                    mc  = self.master.messages.get('MISSION_COUNT', None)
                    mir = self.master.messages.get('MISSION_ITEM_REACHED', None)
                    total = mc.count if mc else 0
                    seq   = mir.seq  if mir else -1

                    if total == 0:
                        self.master.mav.mission_request_list_send(
                            self.master.target_system, self.master.target_component
                        )

                    if total > 0 and seq >= total - 2:
                        print(f"\n[SUAS] Son survey waypoint'e ulaşıldı (seq={seq}) → GUIDED")
                        lat, lon, alt, _, _, _ = get_pose()
                        set_mode(self.master, 'GUIDED')
                        time.sleep(0.5)
                        send_global_goto(self.master, self._target_lat, self._target_lon, alt)
                        self._reset_pid()
                        self._lost_count = 0
                        self._gps_start  = time.time()
                        self.state = 'GPS_GOTO'
                    else:
                        print(f"  [TARGET_SAVED] Mission bitişi bekleniyor... "
                              f"wp={seq}/{total-2 if total>0 else '?'}   ", end='\r')

                # ── GPS_GOTO ──────────────────────────────────────────────────
                if self.state == 'GPS_GOTO':
                    elapsed = time.time() - self._gps_start
                    if cx is not None and self._settle_start is None:
                        self._settle_start = time.time()
                        print(f"\n[SUAS] Hedef görüldü, {GPS_SETTLE_SEC}sn stabilizasyon bekleniyor...")

                    if self._settle_start is not None:
                        settle_elapsed = time.time() - self._settle_start
                        remaining = max(0, GPS_SETTLE_SEC - settle_elapsed)
                        print(f"  [GPS_GOTO] Stabilizasyon {settle_elapsed:.1f}s/{GPS_SETTLE_SEC}s (kalan {remaining:.1f}s)   ", end='\r')
                        if settle_elapsed >= GPS_SETTLE_SEC:
                            print(f"\n[SUAS] Stabilizasyon tamamlandı → IBVS aktif")
                            self._reset_pid()
                            self._lost_count   = 0
                            self._settle_start = None
                            self.state = 'IBVS'
                    else:
                        lat, lon, alt, _, _, _ = get_pose()
                        send_global_goto(self.master, self._target_lat, self._target_lon, alt)
                        print(f"  [GPS_GOTO] {elapsed:.1f}s   ", end='\r')

                # ── IBVS ──────────────────────────────────────────────────────
                if self.state == 'IBVS':
                    if cx is None:
                        self._lost_count += 1
                        stop_vehicle(self.master)
                        if self._lost_count > LOST_LIMIT:
                            print(f"\n[SUAS] Hedef {LOST_LIMIT} frame kayıp → AUTO moda dönülüyor")
                            self._return_to_auto()
                        else:
                            print(f"  [IBVS] Hedef kayıp ({self._lost_count}/{LOST_LIMIT})   ", end='\r')
                    else:
                        self._lost_count = 0
                        ex, ey = self.ibvs.step(self.master, cx, cy, fw, fh)
                        if self._is_centered(ex, ey):
                            self._centered_count += 1
                            if self._centered_count >= CENTER_FRAMES:
                                stop_vehicle(self.master)
                                print(f"\n[SUAS] MERKEZLENDİ! err=({ex:+d},{ey:+d}) → LOGGING")
                                self.state = 'LOGGING'
                        else:
                            self._centered_count = 0

                # ── LOGGING ───────────────────────────────────────────────────
                if self.state == 'LOGGING':
                    lat, lon, alt, roll, pitch, yaw = get_pose()
                    cx2, cy2, _, fw2, fh2 = self._get_det()
                    frame = self._get_frame()

                    tlat, tlon = None, None
                    if cx2 is not None:
                        tlat, tlon = pixel_to_gps(lat, lon, alt, roll, pitch, yaw,
                                                  cx2, cy2, fw2, fh2)
                    ex = (cx2 - fw2 // 2) if cx2 else 0
                    ey = (cy2 - fh2 // 2) if cy2 else 0

                    if frame is not None:
                        save_log(frame, lat, lon, alt, yaw, ex, ey,
                                 tlat or lat, tlon or lon)

                    stop_vehicle(self.master)
                    print("[SUAS] Hedef üzerinde bekliyor. Devam için modu değiştirin.")
                    self.state = 'HOVERING'

                # ── HOVERING ──────────────────────────────────────────────────
                if self.state == 'HOVERING':
                    stop_vehicle(self.master)
                    mode = get_mode(self.master)
                    if mode != 'GUIDED':
                        print(f"\n[SUAS] Mod değişti: {mode} → WAITING_AUTO")
                        self.state = 'WAITING_AUTO'
                    else:
                        print(f"  [HOVERING] Hedef üzerinde bekliyor...   ", end='\r')

                # ── RETURNING ─────────────────────────────────────────────────
                if self.state == 'RETURNING':
                    mode = get_mode(self.master)
                    if mode == 'AUTO':
                        print("[SUAS] AUTO mod onaylandı → MONITORING devam ediyor")
                        self._lost_count    = 0
                        self._confirm_start = None
                        self.state = 'MONITORING'
                    else:
                        print(f"  AUTO bekleniyor (mevcut: {mode})   ", end='\r')

                time.sleep(CTRL_DT)

        except KeyboardInterrupt:
            print("\n\n[SUAS] Durduruldu.")
        finally:
            self._running = False
            stop_vehicle(self.master)
            set_mode(self.master, 'AUTO')
            self.camera.release()
            cv2.destroyAllWindows()
            print("[SUAS] Araç durduruldu, AUTO moda alındı.")

    # ── Yardımcılar ───────────────────────────────────────────────────────────

    def _compute_target_gps(self):
        """GPS örneklerinden median-sigma outlier rejection ile ortalama hesaplar."""
        lats = sorted(s[0] for s in self._gps_samples)
        lons = sorted(s[1] for s in self._gps_samples)
        n = len(lats)
        # Median: outlier'a karşı dayanıklı merkez
        mlat = lats[n // 2] if n % 2 else (lats[n // 2 - 1] + lats[n // 2]) / 2
        mlon = lons[n // 2] if n % 2 else (lons[n // 2 - 1] + lons[n // 2]) / 2
        slat = math.sqrt(sum((v - mlat)**2 for v in lats) / n)
        slon = math.sqrt(sum((v - mlon)**2 for v in lons) / n)
        thresh = 2.0
        clean = [
            (la, lo) for la, lo in self._gps_samples
            if abs(la - mlat) <= thresh * slat + 1e-9
            and abs(lo - mlon) <= thresh * slon + 1e-9
        ]
        if len(clean) < 3:
            clean = self._gps_samples
        tlat = sum(s[0] for s in clean) / len(clean)
        tlon = sum(s[1] for s in clean) / len(clean)
        print(f"[SUAS] ONAYLANDI! ({len(clean)}/{len(self._gps_samples)} temiz örnek)")
        print(f"[SUAS] Hedef GPS → {tlat:.7f}, {tlon:.7f}")
        return tlat, tlon
