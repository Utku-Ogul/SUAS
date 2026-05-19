import time
import threading
import logging
from pymavlink import mavutil
from config.settings import (
    MAVPROXY_UDP, JETSON_ENABLE_CHANNEL,
    SWITCH_ON_THRESHOLD, FAILSAFE_MODE, COMMAND_TIMEOUT_SEC
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/controller.log")
    ]
)
log = logging.getLogger(__name__)


class HierarchyController:
    def __init__(self):
        log.info(f"Bağlanılıyor: {MAVPROXY_UDP}")
        self.conn = mavutil.mavlink_connection(MAVPROXY_UDP)
        self.conn.wait_heartbeat()
        log.info(f"Heartbeat OK — sistem:{self.conn.target_system}")

        self._rc_channels = {}
        self._lock = threading.Lock()
        self._last_command_time = 0
        self.running = True

        threading.Thread(target=self._listen_rc, daemon=True).start()
        threading.Thread(target=self._command_watchdog, daemon=True).start()

    # ── RC dinleyici ──────────────────────────────────────────────────────────

    def _listen_rc(self):
        prev_enabled = False
        while self.running:
            msg = self.conn.recv_match(type="RC_CHANNELS", blocking=True, timeout=1.0)
            if msg:
                with self._lock:
                    for ch in range(1, 17):
                        self._rc_channels[ch] = getattr(msg, f"chan{ch}_raw", 0)

                now_enabled = self.jetson_enabled()

                if prev_enabled and not now_enabled:
                    log.warning("Switch kapandı — LOITER'a alınıyor")
                    self._set_mode(FAILSAFE_MODE)
                    log.info("LOITER aktif, araç sabit.")

                prev_enabled = now_enabled

    # ── Watchdog: komut timeout ───────────────────────────────────────────────

    def _command_watchdog(self):
        """
        Switch açık ve GUIDED moddayken belirli süre komut gelmezse LOITER'a al.
        Jetson scripti çökerse araç sürüklenmez.
        """
        while self.running:
            time.sleep(0.5)
            if not self.jetson_enabled():
                continue
            if self.current_mode() != "GUIDED":
                continue
            elapsed = time.time() - self._last_command_time
            if self._last_command_time > 0 and elapsed > COMMAND_TIMEOUT_SEC:
                log.warning(f"Komut timeout ({elapsed:.1f}s) — LOITER'a alınıyor")
                self._set_mode(FAILSAFE_MODE)
                self._last_command_time = 0

    # ── Durum sorguları ───────────────────────────────────────────────────────

    def jetson_enabled(self):
        with self._lock:
            val = self._rc_channels.get(JETSON_ENABLE_CHANNEL, 0)
        if val == 0:
            return False
        return val > SWITCH_ON_THRESHOLD

    def current_mode(self):
        msg = self.conn.recv_match(type="HEARTBEAT", blocking=True, timeout=2.0)
        if msg:
            return mavutil.mode_string_v10(msg)
        return "UNKNOWN"

    def rc_channel(self, ch):
        with self._lock:
            return self._rc_channels.get(ch, 0)

    # ── Mod değiştirme ────────────────────────────────────────────────────────

    def _set_mode(self, mode_name):
        mode_id = self.conn.mode_mapping().get(mode_name)
        if mode_id is None:
            log.error(f"Mod bulunamadı: {mode_name}")
            return False
        self.conn.mav.set_mode_send(
            self.conn.target_system,
            mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
            mode_id
        )
        for _ in range(20):
            if self.current_mode() == mode_name:
                log.info(f"Mod değişti: {mode_name}")
                return True
            time.sleep(0.1)
        log.error(f"Mod değiştirilemedi: {mode_name}")
        return False

    # ── Komut gönderme ────────────────────────────────────────────────────────

    def send_velocity(self, vx, vy, vz):
        if not self.jetson_enabled():
            log.warning("Switch KAPALI — komut engellendi")
            return False

        if self.current_mode() != "GUIDED":
            log.info("GUIDED'a alınıyor...")
            if not self._set_mode("GUIDED"):
                log.error("GUIDED'a alınamadı — iptal")
                return False

        self.conn.mav.set_position_target_local_ned_send(
            0,
            self.conn.target_system,
            self.conn.target_component,
            mavutil.mavlink.MAV_FRAME_LOCAL_NED,
            0b0000111111000111,
            0, 0, 0,
            vx, vy, vz,
            0, 0, 0,
            0, 0
        )
        self._last_command_time = time.time()
        log.info(f"Hız gönderildi: vx={vx} vy={vy} vz={vz}")
        return True

    def status(self):
        sw_val = self.rc_channel(JETSON_ENABLE_CHANNEL)
        enabled = self.jetson_enabled()
        mode = self.current_mode()
        log.info(
            f"Kanal {JETSON_ENABLE_CHANNEL}={sw_val}µs | "
            f"Switch={'AÇIK' if enabled else 'KAPALI'} | "
            f"Mod={mode}"
        )
        return {"switch": enabled, "mode": mode, "channel_value": sw_val}

    def stop(self):
        self.running = False
