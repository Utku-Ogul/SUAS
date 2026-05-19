import numpy as np
import cv2
from ultralytics import YOLO

MODEL_PATH   = "model/Shortcut_AI_Detect V1/Shortcut/best.pt"
TARGET_CLASS = "Mannequin"
CONF_THRESH  = 0.80


class YoloDetector:
    """YOLO tabanlı hedef dedektörü — YellowDetector ile aynı arayüz."""

    def __init__(self, model_path: str = MODEL_PATH):
        self.model = YOLO(model_path)
        self._target_id = None
        for cid, name in self.model.names.items():
            if name == TARGET_CLASS:
                self._target_id = cid
                break
        if self._target_id is None:
            raise ValueError(f"'{TARGET_CLASS}' sınıfı modelde bulunamadı: {self.model.names}")

    def detect(self, frame):
        """
        Karedeki tüm tespitleri frame üzerine çizer (bbox + label).
        Hedef (Mannequin) yeşil kutu ile vurgulanır.
        Inference 640x640'ta yapılır, koordinatlar orijinal çözünürlüğe ölçeklenir.
        Returns: (cx, cy, area, mask) — hedef yoksa (None, None, 0, mask)
        """
        h, w = frame.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)

        # YOLO içinde letterbox ile 640x640'a ölçekler, koordinatları geri döner
        results = self.model.predict(frame, conf=CONF_THRESH, verbose=False, imgsz=640)

        sx, sy = 1.0, 1.0
        if not results:
            return None, None, 0, mask

        best_box  = None
        best_conf = -1.0

        for box in results[0].boxes:
            cls_id  = int(box.cls)
            conf    = float(box.conf)
            label   = self.model.names[cls_id]
            x1, y1, x2, y2 = (int(v * s) for v, s in zip(box.xyxy[0], [sx, sy, sx, sy]))

            is_target = (cls_id == self._target_id)

            # Hedef → yeşil, diğerleri → turuncu
            color = (0, 255, 0) if is_target else (0, 165, 255)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            tag = f"{label} {conf:.0%}"
            (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
            cv2.rectangle(frame, (x1, y1 - th - 6), (x1 + tw + 4, y1), color, -1)
            cv2.putText(frame, tag, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)

            if is_target and conf > best_conf:
                best_conf = conf
                best_box  = box

        if best_box is None:
            return None, None, 0, mask

        x1, y1, x2, y2 = (int(v * s) for v, s in zip(best_box.xyxy[0], [sx, sy, sx, sy]))
        cx   = (x1 + x2) // 2
        cy   = (y1 + y2) // 2
        area = (x2 - x1) * (y2 - y1)

        cv2.rectangle(mask, (x1, y1), (x2, y2), 255, -1)
        return cx, cy, area, mask
