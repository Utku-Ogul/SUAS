# ── Bağlantı ──────────────────────────────────────────────────────────────────
MAVPROXY_UDP   = "udpin:localhost:14550"
SERIAL_PORT    = "/dev/ttyACM0"
BAUD_RATE      = 115200

# ── RC Switch ─────────────────────────────────────────────────────────────────
JETSON_ENABLE_CHANNEL = 7      # RC'de Jetson enable switch kanalı
SWITCH_ON_THRESHOLD   = 1700   # µs — bu değerin üzerinde switch açık sayılır

# ── Güvenlik ──────────────────────────────────────────────────────────────────
FAILSAFE_MODE         = "LOITER"   # Switch kapanınca geçilecek mod
COMMAND_TIMEOUT_SEC   = 2.0        # Bu süre komut gelmezse failsafe tetiklenir
