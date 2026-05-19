import numpy as np

# ── Kamera ────────────────────────────────────────────────────────────────────
CAMERA_HFOV = 2.0          # mn505_quad_gimbal horizontal_fov (radyan)

# ── Sarı tespit ───────────────────────────────────────────────────────────────
YELLOW_LOW        = np.array([20, 120, 120])
YELLOW_HIGH       = np.array([33, 255, 255])
MIN_CONTOUR_AREA  = 150    # 5x5m platform 45m irtifada ~400px², noise eşiği
DETECT_CONFIRM_SEC = 3.0   # hedef kaç saniye üst üste görülmeli
EDGE_MARGIN_PX    = 15     # kenardaki false positive'leri yoksay

# ── Merkez tolerans ───────────────────────────────────────────────────────────
CENTER_TOL_PX  = 20        # 20px ≈ 4.8m @ 45m
CENTER_FRAMES  = 10        # kaç frame merkezde kalmalı
LOST_LIMIT     = 60        # frame cinsinden kayıp toleransı (60 = 6sn)
GPS_TIMEOUT    = 25.0      # GPS_GOTO için max süre (sn) — şu an kullanılmıyor
GPS_SETTLE_SEC = 2.0       # hedefe varınca IBVS öncesi bekleme (drone stabilizasyon)

# ── IBVS PID (6kg drone) ──────────────────────────────────────────────────────
KP             = 0.003
KI             = 0.0001
KD             = 0.004
MAX_VEL        = 0.8       # m/s
SLOW_ZONE_PX   = 100       # bu px'den itibaren hız ölçeklenir
ERROR_FILTER_A = 0.15      # düşük → daha fazla filtreleme
I_LIMIT        = 40.0
CTRL_DT        = 0.05      # kontrol döngüsü süresi (sn)

# ── Log ───────────────────────────────────────────────────────────────────────
LOG_DIR = "suas_logs"

# ── Mapping / Fotoğraf ────────────────────────────────────────────────────────
PHOTO_DIR             = "survey_photos"
PHOTO_ATTITUDE_THRESH = 3.0    # fotoğraf için max pitch/roll (derece)
PHOTO_ATTITUDE_TIMEOUT = 8.0   # stabilizasyon bekleme limiti (sn)

# ── Bağlantı (Jetson) ─────────────────────────────────────────────────────────
# Orange Cube Telem1 → Jetson UART
JETSON_CONNECT  = "/dev/ttyTHS1,57600"
# A8 kamera → Jetson Ethernet (RTSP)
JETSON_CAMERA   = "rtsp://192.168.144.25:8554/main.264"  # URL'yi teyit et

# ── SCP (Jetson → Ground PC) ──────────────────────────────────────────────────
SCP_ENABLED     = False                  # TODO: Jetson'da True yap
SCP_USER        = "user"                 # ground PC kullanıcı adı
SCP_HOST        = "192.168.144.10"       # ground PC IP (Windows)
SCP_REMOTE_PATH = "C:/Users/user/photos" # ground PC hedef klasör
