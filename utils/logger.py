import cv2
import json
import math
import os
from datetime import datetime
from suas.config import LOG_DIR


def save_log(frame, lat, lon, alt, yaw, ex, ey, target_lat, target_lon):
    os.makedirs(LOG_DIR, exist_ok=True)
    ts        = datetime.now().strftime("%Y%m%d_%H%M%S")
    img_path  = os.path.join(LOG_DIR, f"{ts}.png")
    json_path = os.path.join(LOG_DIR, f"{ts}.json")

    cv2.imwrite(img_path, frame)

    data = {
        "timestamp":     ts,
        "drone_lat":     lat,
        "drone_lon":     lon,
        "drone_alt":     round(alt, 2),
        "drone_yaw":     round(math.degrees(yaw), 1),
        "target_lat":    target_lat,
        "target_lon":    target_lon,
        "pixel_error_x": ex,
        "pixel_error_y": ey,
    }
    with open(json_path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"\n[LOG] Kaydedildi → {img_path}")
    print(f"[LOG] Hedef GPS  → {target_lat:.7f}, {target_lon:.7f}")
