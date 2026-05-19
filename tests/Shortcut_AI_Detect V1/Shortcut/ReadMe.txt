Adımlar:

best.pt dosyasını jetsona kopyala

Jetson üzerinde .engine formatına export et. (Export_TensorRT.py)
	from ultralytics import YOLO

	model = YOLO("best.pt")
	model.export(format="engine", half=True, device=0)

Jetsonda .engine formatı ile çalıştır. (RealTime_Detect.py dosyasındaki model yolunu .engine olarak değiştir)
	model = YOLO("best.engine")  # .pt değil .engine

Çalıştırma Komutu:
	cmd -> python3 RealTime_Detect.py
