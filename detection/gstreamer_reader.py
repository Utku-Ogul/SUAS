import threading
import time
import numpy as np

try:
    import gi
    gi.require_version('Gst', '1.0')
    gi.require_version('GstApp', '1.0')
    from gi.repository import Gst, GstApp
    GST_AVAILABLE = True
except Exception:
    GST_AVAILABLE = False

try:
    from gz.transport13 import Node as GzNode
    from gz.msgs10.boolean_pb2 import Boolean as GzBoolean
    GZ_AVAILABLE = True
except ImportError:
    GZ_AVAILABLE = False


class GStreamerUDPReader:
    def __init__(self, port=5601, width=640, height=480):
        if not GST_AVAILABLE:
            raise RuntimeError("GStreamer Python bindings bulunamadı!")
        Gst.init(None)
        self.width  = width
        self.height = height
        self._frame = None
        self._lock  = threading.Lock()

        pipeline_str = (
            f"udpsrc port={port} "
            f"caps=\"application/x-rtp,encoding-name=H264,payload=96\" ! "
            "rtph264depay ! h264parse ! avdec_h264 ! "
            "videoconvert ! video/x-raw,format=BGR ! "
            "appsink name=sink emit-signals=true max-buffers=1 drop=true sync=false"
        )
        self.pipeline = Gst.parse_launch(pipeline_str)
        self.appsink  = self.pipeline.get_by_name('sink')
        self.appsink.connect('new-sample', self._on_sample)
        self.pipeline.set_state(Gst.State.PLAYING)
        print(f"[KAMERA] GStreamer UDP başlatıldı (port={port})")

        if GZ_AVAILABLE:
            threading.Thread(target=self._enable_streaming_loop, daemon=True).start()

    def _enable_streaming_loop(self):
        node = GzNode()
        pub = None
        enable_topic = None
        msg = GzBoolean()
        msg.data = True
        for _ in range(30):
            with self._lock:
                if self._frame is not None:
                    return
            if enable_topic is None:
                topics = node.topic_list()
                enable_topic = next((t for t in topics if 'enable_streaming' in t), None)
                if enable_topic:
                    pub = node.advertise(enable_topic, GzBoolean)
                    time.sleep(0.3)
            if pub is not None:
                pub.publish(msg)
            time.sleep(2)

    def _on_sample(self, sink):
        sample = sink.emit('pull-sample')
        if sample is None:
            return Gst.FlowReturn.OK
        buf  = sample.get_buffer()
        caps = sample.get_caps()
        st   = caps.get_structure(0)
        w    = st.get_int('width').value
        h    = st.get_int('height').value
        ok, mi = buf.map(Gst.MapFlags.READ)
        if ok:
            frame = np.frombuffer(mi.data, dtype=np.uint8).reshape((h, w, 3))
            with self._lock:
                self._frame = frame.copy()
            buf.unmap(mi)
        return Gst.FlowReturn.OK

    def read(self):
        with self._lock:
            if self._frame is None:
                return False, None
            return True, self._frame.copy()

    def release(self):
        self.pipeline.set_state(Gst.State.NULL)
