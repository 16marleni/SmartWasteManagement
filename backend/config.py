
# ==========================================
# SMART WASTE MANAGEMENT
# CONFIGURACION DEL BACKEND
# ==========================================

# Centraliza la configuracion de MQTT,
# credenciales, certificado TLS y base de datos.

import os

from pathlib import Path
from dotenv import load_dotenv


# ==========================================
# DIRECTORIO BASE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


# ==========================================
# CONFIGURACION MQTT
# ==========================================

MQTT_BROKER = os.getenv("MQTT_BROKER")

MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))

MQTT_USER = os.getenv("MQTT_USER")

MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")

MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID")


# ==========================================
# TOPICOS MQTT
# ==========================================

TOPIC_DATOS = os.getenv("TOPIC_DATOS")

TOPIC_COMANDOS = os.getenv("TOPIC_COMANDOS")


# ==========================================
# CERTIFICADO TLS
# ==========================================

MQTT_CERT = BASE_DIR / os.getenv(
    "MQTT_CERT",
    "emqx_ca.txt"
)


# ==========================================
# CONFIGURACION DE BASE DE DATOS
# ==========================================

DATABASE_PATH = BASE_DIR / os.getenv(
    "DATABASE_NAME",
    "smart_waste.db"
)

SCHEMA_PATH = BASE_DIR / "schema.sql"


# ==========================================
# CONFIGURACION DE RESPALDO Y RECUPERACION
# ==========================================

BACKUP_DIR = BASE_DIR / "backups"

QUARANTINE_DIR = BASE_DIR / "cuarentena"

# Intervalo de respaldo en segundos.
BACKUP_INTERVAL = 300

# Cantidad maxima de respaldos conservados.
BACKUP_MAX_FILES = 5


# ==========================================
# CONFIGURACION THINGSPEAK
# ==========================================

THINGSPEAK_ENABLED = os.getenv(
    "THINGSPEAK_ENABLED", "False"
).lower() == "true"

THINGSPEAK_CHANNEL_ID = os.getenv(
    "THINGSPEAK_CHANNEL_ID"
)

THINGSPEAK_WRITE_API_KEY = os.getenv(
    "THINGSPEAK_WRITE_API_KEY"
)

THINGSPEAK_READ_API_KEY = os.getenv(
    "THINGSPEAK_READ_API_KEY"
)

THINGSPEAK_UPDATE_INTERVAL = max(
    20,
    int(os.getenv("THINGSPEAK_UPDATE_INTERVAL", "20"))
)

THINGSPEAK_URL = "https://api.thingspeak.com"


# ==========================================
# CONFIGURACION TALKBACK
# ==========================================

TALKBACK_ID = os.getenv("TALKBACK_ID")

TALKBACK_API_KEY = os.getenv("TALKBACK_API_KEY")

TALKBACK_CHECK_INTERVAL = max(
    5,
    int(os.getenv("TALKBACK_CHECK_INTERVAL", "5"))
)
