
# ==========================================
# SMART WASTE MANAGEMENT
# PLANTILLA DE CONFIGURACION GENERAL
# ==========================================

# Copiar este archivo y renombrarlo como config.py.
# Completar las credenciales correspondientes.
#
# No publicar el archivo config.py con
# credenciales privadas en GitHub.


# ==========================================
# SENSORES
# ==========================================

PIN_DHT22 = 2
PIN_TRIG = 3
PIN_ECHO = 4
PIN_PIR = 5


# ==========================================
# ACTUADORES
# ==========================================

PIN_SERVO = 6
PIN_LED_RED = 10
PIN_LED_GREEN = 11
PIN_LED_BLUE = 12
PIN_BUZZER = 13


# ==========================================
# CONFIGURACION DEL CONTENEDOR
# ==========================================

PROFUNDIDAD_CONTENEDOR = 100  # centimetros


# ==========================================
# UMBRALES DE LLENADO
# ==========================================

UMBRAL_MEDIO = 70
UMBRAL_LLENO = 90


# ==========================================
# TEMPORIZADORES (MILISEGUNDOS)
# ==========================================

INTERVALO_ULTRASONICO = 500
INTERVALO_AMBIENTE = 3000
INTERVALO_MOVIMIENTO = 200
TIEMPO_CIERRE_TAPA = 3000


# ==========================================
# SERVOMOTOR
# ==========================================

SERVO_CERRADO = 0
SERVO_ABIERTO = 90


# ==========================================
# BUZZER
# ==========================================

FRECUENCIA_BUZZER = 2000


# ==========================================
# CONEXION WIFI
# ==========================================

# Red predeterminada del simulador Wokwi.

WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""


# ==========================================
# CONEXION MQTT - EMQX CLOUD
# ==========================================

MQTT_BROKER = "tu_broker.emqxsl.com"
MQTT_PORT = 8883

MQTT_USER = "tu_usuario_mqtt"
MQTT_PASSWORD = "tu_contrasena_mqtt"


# ==========================================
# CERTIFICADO DE SEGURIDAD TLS
# ==========================================

MQTT_CERT = "emqx_ca.txt"


# ==========================================
# TOPICOS MQTT
# ==========================================

TOPIC_DATOS = "swm/contenedor/datos"
TOPIC_COMANDOS = "swm/contenedor/comandos"


# ==========================================
# IDENTIFICADOR DEL DISPOSITIVO
# ==========================================

MQTT_CLIENT_ID = "swm_pico01"
