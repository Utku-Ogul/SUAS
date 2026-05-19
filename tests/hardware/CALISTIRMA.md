# Donanım Testleri — Çalıştırma Kılavuzu

## Önce

```bash
# Seri port iznini ver (bir kere yeterli, logout/login gerekir)
sudo usermod -a -G dialout $USER

# Python bağımlılıkları
pip3 install pymavlink opencv-python
```

## Sıra

### 1. Sadece Orange Cube
```bash
python3 -m pytest suas/tests/hardware/test_orangecube.py -v -s
```
GPS fix testi açık alanda ~30-60sn sürer.

### 2. Sadece kamera
```bash
python3 -m pytest suas/tests/hardware/test_kamera.py -v -s

# RTSP URL farklıysa:
RTSP_URL=rtsp://192.168.144.25:8554/main.264 python3 -m pytest suas/tests/hardware/test_kamera.py -v -s
```

### 3. İkisi birden (entegrasyon)
```bash
python3 -m pytest suas/tests/hardware/test_entegrasyon.py -v -s
```

### 4. Hepsi
```bash
python3 -m pytest suas/tests/hardware/ -v -s
```

## Donanım yoksa test atlanır
Bağlı olmayan donanım için testler `SKIP` olarak geçer, hata vermez.

## Sabitler
| Değişken | Varsayılan |
|---|---|
| Serial port | `/dev/ttyTHS1` |
| Baud rate | `57600` |
| RTSP URL | `rtsp://192.168.144.25:8554/main.264` |

RTSP URL'yi `RTSP_URL` ortam değişkeniyle değiştirebilirsin.
