import threading
import cv2


class RTSPReader:
    def __init__(self, url):
        self._url     = url
        self._frame   = None
        self._lock    = threading.Lock()
        self._running = False

        cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
        if not cap.isOpened():
            raise RuntimeError(f"[KAMERA] RTSP bağlantısı açılamadı: {url}")

        # Buffer'ı minimumda tut — eski frame'ler birikmesin
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self._cap     = cap
        self._running = True
        threading.Thread(target=self._read_loop, daemon=True).start()
        print(f"[KAMERA] RTSP başlatıldı → {url}")

    def _read_loop(self):
        """Sürekli okur, sadece en son frame'i tutar — buffer dolmasını önler."""
        while self._running:
            ret, frame = self._cap.read()
            if not ret:
                continue
            with self._lock:
                self._frame = frame  # eski frame'i at, yenisini koy

    def read(self):
        with self._lock:
            if self._frame is None:
                return False, None
            return True, self._frame.copy()

    def release(self):
        self._running = False
        self._cap.release()
