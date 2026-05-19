import cv2
from suas.config import YELLOW_LOW, YELLOW_HIGH, MIN_CONTOUR_AREA, EDGE_MARGIN_PX


class YellowDetector:
    def __init__(self):
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))

    def detect(self, frame):
        """
        Karedeki en büyük sarı nesneyi döndürür.
        Returns: (cx, cy, area, mask) — hedef yoksa (None, None, 0, mask)
        """
        hsv  = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, YELLOW_LOW, YELLOW_HIGH)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  self.kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None, None, 0, mask

        largest = max(contours, key=cv2.contourArea)
        area    = cv2.contourArea(largest)
        if area < MIN_CONTOUR_AREA:
            return None, None, 0, mask

        M = cv2.moments(largest)
        if M['m00'] == 0:
            return None, None, 0, mask

        cx = int(M['m10'] / M['m00'])
        cy = int(M['m01'] / M['m00'])
        h, w = frame.shape[:2]

        # Kenardaki gölge/yansıma false positive'lerini yoksay
        if cx < EDGE_MARGIN_PX or cx > w - EDGE_MARGIN_PX:
            return None, None, 0, mask
        if cy < EDGE_MARGIN_PX or cy > h - EDGE_MARGIN_PX:
            return None, None, 0, mask

        return cx, cy, area, mask
