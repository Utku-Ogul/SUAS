import math
from suas.config import KP, KI, KD, MAX_VEL, SLOW_ZONE_PX, ERROR_FILTER_A, I_LIMIT, CTRL_DT
from suas.vehicle.control import send_ned_velocity
from suas.vehicle.pose import get_pose


class IBVSController:
    """Image-Based Visual Servoing PID kontrolcüsü."""

    def __init__(self):
        self._filt_err = (0.0, 0.0)
        self._prev_err = (0.0, 0.0)
        self._int_err  = (0.0, 0.0)

    def reset(self):
        self._filt_err = (0.0, 0.0)
        self._prev_err = (0.0, 0.0)
        self._int_err  = (0.0, 0.0)

    def step(self, master, cx, cy, fw, fh):
        """
        Piksel hatasını NED hız komutuna çevirir ve gönderir.
        Returns: (raw_ex, raw_ey) piksel hatası
        """
        raw_ex = cx - fw // 2
        raw_ey = cy - fh // 2

        # Exponential moving average filtresi
        fx = self._filt_err[0] * (1 - ERROR_FILTER_A) + raw_ex * ERROR_FILTER_A
        fy = self._filt_err[1] * (1 - ERROR_FILTER_A) + raw_ey * ERROR_FILTER_A
        self._filt_err = (fx, fy)

        dx = fx - self._prev_err[0]
        dy = fy - self._prev_err[1]
        self._prev_err = (fx, fy)

        ix = max(-I_LIMIT, min(I_LIMIT, self._int_err[0] + fx * CTRL_DT))
        iy = max(-I_LIMIT, min(I_LIMIT, self._int_err[1] + fy * CTRL_DT))
        self._int_err = (ix, iy)

        vx_body = -(KP * fy + KI * iy + KD * dy)
        vy_body =  (KP * fx + KI * ix + KD * dx)

        err_dist = math.sqrt(fx*fx + fy*fy)
        if err_dist < SLOW_ZONE_PX:
            scale = max(err_dist / SLOW_ZONE_PX, 0.05)
            vx_body *= scale
            vy_body *= scale

        speed = math.sqrt(vx_body**2 + vy_body**2)
        if speed > MAX_VEL:
            vx_body *= MAX_VEL / speed
            vy_body *= MAX_VEL / speed

        # Body → NED dönüşümü
        _, _, _, _, _, yaw = get_pose()
        cy_val = math.cos(yaw)
        sy_val = math.sin(yaw)
        vx_ned = vx_body * cy_val - vy_body * sy_val
        vy_ned = vx_body * sy_val + vy_body * cy_val

        send_ned_velocity(master, vx_ned, vy_ned)
        print(f"  [IBVS] err=({raw_ex:+d},{raw_ey:+d}) "
              f"filt=({fx:+.0f},{fy:+.0f}) "
              f"v=({vx_ned:+.3f},{vy_ned:+.3f})   ", end='\r')
        return raw_ex, raw_ey
