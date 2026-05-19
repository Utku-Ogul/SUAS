from ultralytics import YOLO
import cv2

# Modeli yükle
model = YOLO(r"/home/mjin/Desktop/Shortcut_AI_Detect V1/Shortcut/best.pt")

# Testi başlat (Video veya 0 yazarak web kamerasını kullanabilirsin)
results = model.predict(source="0", conf=0.70, save=True, show=True)

# Tespit edilen verileri otonom sistem için ayıklama
for r in results:
    for box in r.boxes:
        c = int(box.cls)
        name = model.names[c]
        conf = float(box.conf)
        if conf >= 0.70:
            print(f"Tespit: {name} | Güven: {conf:.2f}")