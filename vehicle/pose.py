import threading

_pose_cache = {'lat': 0.0, 'lon': 0.0, 'alt': 0.0,
               'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0}
_pose_lock  = threading.Lock()


def start_pose_thread(master):
    """Arka planda MAVLink'i dinleyip pose önbelleğini günceller."""
    def _loop():
        while True:
            try:
                msg = master.recv_match(
                    type=['ATTITUDE', 'GLOBAL_POSITION_INT'],
                    blocking=True, timeout=1.0
                )
                if msg is None:
                    continue
                with _pose_lock:
                    if msg.get_type() == 'ATTITUDE':
                        _pose_cache['roll']  = msg.roll
                        _pose_cache['pitch'] = msg.pitch
                        _pose_cache['yaw']   = msg.yaw
                    elif msg.get_type() == 'GLOBAL_POSITION_INT':
                        _pose_cache['lat'] = msg.lat / 1e7
                        _pose_cache['lon'] = msg.lon / 1e7
                        _pose_cache['alt'] = msg.relative_alt / 1000.0
            except Exception:
                break

    threading.Thread(target=_loop, daemon=True).start()


def get_pose():
    with _pose_lock:
        return (
            _pose_cache['lat'],
            _pose_cache['lon'],
            _pose_cache['alt'],
            _pose_cache['roll'],
            _pose_cache['pitch'],
            _pose_cache['yaw'],
        )
