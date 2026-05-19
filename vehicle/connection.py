from pymavlink import mavutil


def connect_vehicle(connection_string):
    print(f"[BAĞLANTI] {connection_string} adresine bağlanılıyor...")
    master = mavutil.mavlink_connection(connection_string)
    master.wait_heartbeat()
    print(f"[BAĞLANTI] Heartbeat — sistem={master.target_system}")
    return master
