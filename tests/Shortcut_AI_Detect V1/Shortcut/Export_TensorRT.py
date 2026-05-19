from ultralytics import YOLO

model = YOLO(r"runs/detect/SUAS_Training/yolo11_tent_mannequin/weights/best.pt")

# TensorRT .engine formatına export et
model.export(format="engine", half=True, device=0)

print("Export tamamlandi: best.engine olusturuldu.")
