from ultralytics import YOLO

# 1. Kendi eğittiğin ağırlıkları yükle
model = YOLO(r"runs/detect/SUAS_Training/yolo11_tent_mannequin/weights/best.pt")

# 2. Tahmin yürüt
# source: fotoğraf yolu, ekran görüntüsü veya klasör olabilir
results = model.predict(source=r'C:\Users\Burak\Desktop\Desktop\SUAS26\Manken\MankenFoto (33).jpg', save=True, conf=0.3)

# 3. Ekranda göster (isteğe bağlı)
for r in results:
    r.show()