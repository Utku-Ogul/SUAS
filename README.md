# SUAS — Otonom Hedef Takip ve Alan Haritalama

ArduPilot tabanlı otonom insansız hava aracı sistemi. İki görevi paralel yürütür:

1. **Mapping** — Survey uçuşu sırasında her waypoint'te GPS-etiketli fotoğraf çeker
2. **Hedef Takip** — Kamerada sarı hedefi tespit edip IBVS ile üzerine iner

Jetson üzerinde çalışacak şekilde tasarlanmıştır. Simülasyonda ArduPilot SITL + Gazebo ile test edilir.

---

## Dizin Yapısı

```
suas/
├── config.py                  # Tüm parametreler (IBVS, HSV, SCP, mapping)
├── main.py                    # Giriş noktası
├── tracker.py                 # SUAS state machine
│
├── detection/
│   ├── color_detector.py      # HSV tabanlı sarı nesne tespiti
│   └── gstreamer_reader.py    # GStreamer UDP kamera okuyucu (simülasyon)
│
├── vehicle/
│   ├── connection.py          # MAVLink bağlantısı
│   ├── control.py             # Mod değiştirme, hız/konum komutları
│   └── pose.py                # Arka plan thread ile GPS + attitude önbelleği
│
├── navigation/
│   ├── geo.py                 # Piksel → GPS koordinat dönüşümü
│   └── ibvs.py                # Image-Based Visual Servoing PID kontrolcüsü
│
├── mapping/
│   ├── photo_capture.py       # Waypoint bazlı fotoğraf çekme
│   ├── scp_sender.py          # Arka planda SCP ile ground PC'ye gönderme
│   └── exif_writer.py         # Fotoğraflara GPS EXIF verisi gömme
│
└── utils/
    └── logger.py              # Hedef tespiti log + ekran görüntüsü
```

---

## Gereksinimler

```bash
pip3 install pymavlink opencv-python numpy piexif
```

GStreamer (simülasyon için):
```bash
sudo apt install python3-gi gstreamer1.0-tools gstreamer1.0-plugins-good \
                 gstreamer1.0-libav gir1.2-gst-plugins-base-1.0
```

---

## Çalıştırma

### Simülasyon (Ubuntu)
```bash
# suas/ klasörünün üst dizininden çalıştır
python3 -m suas.main
python3 -m suas.main --connect udpin:0.0.0.0:14560 --camera udp:5601
```

### Sadece hedef takip (mapping kapalı)
```bash
python3 -m suas.main --no-mapping
```

### Jetson (gerçek uçuş)
```bash
python3 -m suas.main --connect /dev/ttyUSB0,57600 --camera rtsp://192.168.x.x:554/stream
```

---

## Tam Görev Akışı

```
Mission Planner'da Simple Grid oluştur
    → WP Delay = 4sn, LOITER_UNLIM sona ekle, MIS_RESTART=0
    → Görevi yükle ve AUTO moda al

Drone AUTO modda survey uçuşu başlatır
    │
    ├── [MAPPING - paralel]
    │     Her waypoint'e gelince:
    │       1. pitch/roll < 3° olana kadar bekle
    │       2. Fotoğraf çek (JPEG, GPS EXIF gömülü)
    │       3. survey_photos/ klasörüne kaydet
    │       4. SCP_ENABLED=True ise ground PC'ye gönder
    │
    └── [SUAS TRACKER - paralel]
          Kamerada sarı hedef tespit edince:
            1. 1sn boyunca GPS örnekleri topla (outlier rejection)
            2. Hedef GPS koordinatını kaydet → TARGET_SAVED
          Survey son waypoint'e ulaşınca:
            3. GUIDED moda geç
            4. Hedef GPS'e git → GPS_GOTO
            5. 2sn stabilizasyon bekle
            6. Hedef kamerada görününce IBVS aktif
            7. Drone hedef üzerine merkezlenir → HOVERING
```

---

## State Machine

```
WAITING_AUTO ──── AUTO modu algılandı ────► MONITORING
MONITORING ─────── sarı onaylandı (1sn) ──► TARGET_SAVED
TARGET_SAVED ────── son WP'ye ulaşıldı ───► GPS_GOTO
GPS_GOTO ─────────── hedef kamerada ───────► IBVS
IBVS ─────────────── merkezlendi (10f) ────► LOGGING → HOVERING
HOVERING ──────────── mod değişti ─────────► WAITING_AUTO
```

---

## Önemli Parametreler (config.py)

| Parametre | Varsayılan | Açıklama |
|-----------|-----------|----------|
| `CAMERA_HFOV` | 2.0 rad | Kamera yatay görüş açısı |
| `DETECT_CONFIRM_SEC` | 1.0 sn | Sarı hedef onay süresi |
| `GPS_SETTLE_SEC` | 2.0 sn | GPS_GOTO'dan IBVS'e geçiş bekleme |
| `CENTER_TOL_PX` | 20 px | Merkez toleransı |
| `LOST_LIMIT` | 60 frame | IBVS'de hedef kayıp limiti |
| `KP / KD` | 0.003 / 0.004 | IBVS PID katsayıları |
| `MAX_VEL` | 0.8 m/s | IBVS maksimum hız |
| `PHOTO_ATTITUDE_THRESH` | 3.0° | Fotoğraf için max pitch/roll |
| `SCP_ENABLED` | False | Jetson'da True yap |
| `SCP_HOST` | 192.168.144.10 | Ground PC IP |

---

## Mission Planner Ayarları

1. **Simple Grid** oluştur
2. Tüm waypoint'lere **Delay = 4sn** ekle
3. Waypoint listesi sonuna **LOITER_UNLIM** ekle
4. `MIS_RESTART = 0` (görev bitince yeniden başlamasın)
5. Görevi yükle → AUTO moda al

---

## Saha → Jetson Geçişi İçin Yapılacaklar

- [ ] `detection/rtsp_reader.py` yaz — A8 RTSP kamera desteği
- [ ] `config.py`'de `SCP_ENABLED = True` yap
- [ ] `SCP_USER`, `SCP_HOST`, `SCP_REMOTE_PATH` ayarla
- [ ] SSH key kurulumu (şifresiz SCP için)
- [ ] `CAMERA_HFOV` değerini gerçek A8 kameraya göre güncelle
