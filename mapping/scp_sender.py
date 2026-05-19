import subprocess
import threading
import queue

from suas.config import SCP_ENABLED, SCP_USER, SCP_HOST, SCP_REMOTE_PATH


class SCPSender:
    """Fotoğrafları arka planda ground PC'ye gönderir. Uçuşu bloklamaz."""

    def __init__(self):
        self._queue  = queue.Queue()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def send(self, local_path):
        """Gönderme kuyruğuna ekle (non-blocking)."""
        if not SCP_ENABLED:
            return
        self._queue.put(local_path)

    def _loop(self):
        while True:
            local_path = self._queue.get()
            try:
                dest = f"{SCP_USER}@{SCP_HOST}:{SCP_REMOTE_PATH}/"
                result = subprocess.run(
                    ['scp', '-o', 'StrictHostKeyChecking=no', '-o', 'ConnectTimeout=5',
                     local_path, dest],
                    capture_output=True, text=True, timeout=30
                )
                if result.returncode == 0:
                    print(f"  [SCP] Gönderildi → {dest}")
                else:
                    print(f"  [SCP] HATA: {result.stderr.strip()}")
            except Exception as e:
                print(f"  [SCP] HATA: {e}")
            finally:
                self._queue.task_done()
