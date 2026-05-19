import math
from suas.config import CAMERA_HFOV


def pixel_to_gps(lat, lon, alt, roll, pitch, yaw, px, py, fw, fh):
    """
    Nadir kamera + tam rotation matrix ile piksel koordinatını GPS'e çevirir.
    Returns: (target_lat, target_lon) veya (None, None)
    """
    if alt < 0.5:
        return None, None

    vfov = CAMERA_HFOV * (fh / fw)

    ray_bx = -((py - fh / 2) / fh) * math.tan(vfov / 2) * 2
    ray_by =  ((px - fw / 2) / fw) * math.tan(CAMERA_HFOV / 2) * 2
    ray_bz = 1.0  # nadir: +Z aşağı (NED down pozitif)

    cr, sr = math.cos(roll),  math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw),   math.sin(yaw)

    north = (cy*cp)*ray_bx + (cy*sp*sr - sy*cr)*ray_by + (cy*sp*cr + sy*sr)*ray_bz
    east  = (sy*cp)*ray_bx + (sy*sp*sr + cy*cr)*ray_by + (sy*sp*cr - cy*sr)*ray_bz
    down  = (  -sp)*ray_bx + (      cp*sr      )*ray_by + (      cp*cr     )*ray_bz

    if down <= 0:
        return None, None

    t       = alt / down
    north_m = north * t
    east_m  = east  * t

    R          = 6371000.0
    target_lat = lat + math.degrees(north_m / R)
    target_lon = lon + math.degrees(east_m / (R * math.cos(math.radians(lat))))
    return target_lat, target_lon
