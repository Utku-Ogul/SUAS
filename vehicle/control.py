from pymavlink import mavutil


def get_mode(master):
    return master.flightmode


def set_mode(master, mode_name):
    mode_id = master.mode_mapping().get(mode_name)
    if mode_id is None:
        print(f"[MOD] HATA: {mode_name} modu bulunamadı!")
        return False
    master.mav.set_mode_send(
        master.target_system,
        mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
        mode_id,
    )
    print(f"[MOD] {mode_name} modu gönderildi.")
    return True


def send_global_goto(master, lat, lon, alt):
    master.mav.set_position_target_global_int_send(
        0,
        master.target_system, master.target_component,
        mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
        0b0000111111111000,
        int(lat * 1e7), int(lon * 1e7), alt,
        0, 0, 0,
        0, 0, 0,
        0, 0,
    )


def send_ned_velocity(master, vx, vy, vz=0.0):
    master.mav.set_position_target_local_ned_send(
        0,
        master.target_system, master.target_component,
        mavutil.mavlink.MAV_FRAME_LOCAL_NED,
        0b0000111111000111,
        0, 0, 0,
        vx, vy, vz,
        0, 0, 0,
        0, 0,
    )


def stop_vehicle(master):
    send_ned_velocity(master, 0, 0, 0)
