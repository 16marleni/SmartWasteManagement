
# ==========================================
# SMART WASTE MANAGEMENT
# CLIENTE MQTT
# ==========================================

# Gestiona Wi-Fi, TLS, conexion MQTT,
# publicacion, comandos y reconexion.
#
# Incluye soporte para publicaciones QoS 1
# y almacenamiento resiliente.

import network
import time
import ssl
import ubinascii
import ntptime
import machine
import random

from umqtt import MQTTClient

from config import (
    WIFI_SSID,
    WIFI_PASSWORD,
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_USER,
    MQTT_PASSWORD,
    MQTT_CERT,
    MQTT_CLIENT_ID,
    TOPIC_DATOS,
    TOPIC_COMANDOS
)


# ==========================================
# VARIABLES INTERNAS
# ==========================================

_cliente = None
_callback = None

_wifi = network.WLAN(network.STA_IF)

_wifi_conectando = False
_inicio_wifi = 0

_hora_sincronizada = False
_indice_ntp = 0

_ultimo_ping = time.ticks_ms()
_ultimo_intento = time.ticks_add(
    time.ticks_ms(), -5000
)

INTERVALO_PING = 30000
INTERVALO_RECONEXION = 5000

TIMEOUT_WIFI = 60000
TIMEOUT_MQTT = 5

MAX_FALLOS_MQTT = 3

_fallos_mqtt = 0

SERVIDORES_NTP = [
    "162.159.200.1",
    "time.cloudflare.com",
    "time.google.com",
    "pool.ntp.org"
]


# ==========================================
# CONEXION WIFI
# ==========================================

def conectar_wifi():

    global _wifi

    _wifi = network.WLAN(network.STA_IF)
    _wifi.active(True)

    if _wifi.isconnected():
        return True

    print("[WIFI] Conectando al Wi-Fi de Wokwi...")

    _wifi.connect(WIFI_SSID, WIFI_PASSWORD)

    intentos = 0

    while not _wifi.isconnected() and intentos < 30:

        time.sleep(1)
        intentos += 1

    if not _wifi.isconnected():

        print("[WIFI] No se pudo conectar")
        print("[WIFI] Estado:", _wifi.status())

        return False

    print("[WIFI] Conexion establecida")
    print("[WIFI] IP:", _wifi.ifconfig()[0])

    return True
# ==========================================
# SINCRONIZACION DE HORA
# ==========================================

def sincronizar_hora():

    global _hora_sincronizada
    global _indice_ntp

    if _hora_sincronizada:
        return True

    ntptime.timeout = 5

    servidor = SERVIDORES_NTP[_indice_ntp]

    ntptime.host = servidor

    _indice_ntp = (
        _indice_ntp + 1
    ) % len(SERVIDORES_NTP)

    try:

        ntptime.settime()

        if time.localtime()[0] >= 2026:

            _hora_sincronizada = True

            print("[NTP] Hora sincronizada")

            return True

    except Exception as error:

        print("[NTP] Error:", error)

    return False


def hora_sincronizada():

    return _hora_sincronizada


# ==========================================
# CERTIFICADO TLS
# ==========================================

def crear_contexto_tls():

    with open(MQTT_CERT, "r") as archivo:

        lineas = archivo.read().splitlines()

    contenido = "".join(lineas[1:-1])

    certificado_der = ubinascii.a2b_base64(
        contenido
    )

    contexto = ssl.SSLContext(
        ssl.PROTOCOL_TLS_CLIENT
    )

    contexto.verify_mode = ssl.CERT_REQUIRED

    contexto.load_verify_locations(
        cadata=certificado_der
    )

    print("[TLS] Certificado configurado")

    return contexto


# ==========================================
# IDENTIFICADOR DEL CLIENTE
# ==========================================

def generar_client_id():

    identificador = ubinascii.hexlify(
        machine.unique_id()
    ).decode()

    sufijo = "{:04x}".format(
        random.getrandbits(16)
    )

    return (
        MQTT_CLIENT_ID + "_" +
        identificador + "_" + sufijo
    )


# ==========================================
# DESCARTAR CONEXION DANADA
# ==========================================

def perder_conexion(error):

    global _cliente
    global _ultimo_intento

    print("[MQTT] Conexion perdida:", error)

    if _cliente is not None:

        try:
            _cliente.sock.close()
        except Exception:
            pass

    _cliente = None

    _ultimo_intento = time.ticks_ms()


# ==========================================
# VERIFICAR CONEXION
# ==========================================

def mqtt_conectado():

    return (
        _cliente is not None
        and _wifi.isconnected()
    )


# ==========================================
# REINICIAR INTERFAZ WIFI
# ==========================================

def reiniciar_wifi():

    global _wifi
    global _wifi_conectando

    print("[WIFI] Reiniciando interfaz de red...")

    try:

        _wifi.disconnect()

    except Exception:
        pass

    try:

        _wifi.active(False)

        time.sleep_ms(500)

        _wifi.active(True)

        _wifi_conectando = False

        print("[WIFI] Interfaz reiniciada")

    except Exception as error:

        print("[WIFI] Error reiniciando:", error)


# ==========================================
# ESTABLECER CONEXION MQTT
# ==========================================

def conectar_mqtt():

    global _cliente
    global _ultimo_ping
    global _fallos_mqtt

    if mqtt_conectado():

        return _cliente

    cliente = None

    try:

        if not conectar_wifi():

            return None

        if not sincronizar_hora():

            return None

        contexto_tls = crear_contexto_tls()

        identificador = generar_client_id()

        cliente = MQTTClient(

            client_id=identificador.encode(),

            server=MQTT_BROKER,

            port=MQTT_PORT,

            user=MQTT_USER.encode(),

            password=MQTT_PASSWORD.encode(),

            keepalive=60,

            ssl=contexto_tls

        )

        if _callback is not None:

            cliente.set_callback(_callback)

        cliente.connect(
            timeout=TIMEOUT_MQTT
        )

        if _callback is not None:

            cliente.subscribe(
                TOPIC_COMANDOS.encode()
            )

        _cliente = cliente

        _ultimo_ping = time.ticks_ms()

        # Reiniciar contador de fallos
        # cuando la conexion sea exitosa.

        _fallos_mqtt = 0

        print("[MQTT] Conexion establecida")

        print("[MQTT] Cliente ID:", identificador)

        if _callback is not None:

            print(
                "[MQTT] Suscrito a:",
                TOPIC_COMANDOS
            )

        return cliente

    except Exception as error:

        print("[MQTT] Error de conexion:", error)

        if cliente is not None:

            try:

                cliente.sock.close()

            except Exception:
                pass

        _cliente = None

        # Registrar intentos fallidos.

        _fallos_mqtt += 1

        print(
            "[MQTT] Fallos consecutivos:",
            _fallos_mqtt
        )

        # Reiniciar Wi-Fi cuando se alcance
        # el limite de intentos fallidos.

        if _fallos_mqtt >= MAX_FALLOS_MQTT:

            print("[MQTT] Limite de fallos alcanzado")

            reiniciar_wifi()

            _fallos_mqtt = 0

        return None



# ==========================================
# REGISTRAR SUSCRIPCION
# ==========================================

def suscribir_comandos(cliente, funcion_callback):

    global _callback

    _callback = funcion_callback

    if _cliente is not None:

        try:

            _cliente.set_callback(_callback)

            _cliente.subscribe(
                TOPIC_COMANDOS.encode()
            )

            print("[MQTT] Suscrito a comandos")

        except Exception as error:

            perder_conexion(error)


# ==========================================
# PUBLICAR DATOS
# ==========================================

def publicar_datos(cliente, mensaje, qos=0):

    if not mqtt_conectado():
        return False

    try:

        _cliente.publish(
            TOPIC_DATOS.encode(),
            mensaje.encode("utf-8"),
            qos=qos
        )

        return True

    except Exception as error:

        perder_conexion(error)

        return False


# ==========================================
# REVISAR MENSAJES Y RECONEXION
# ==========================================

def revisar_comandos(cliente=None):

    global _ultimo_ping
    global _ultimo_intento

    ahora = time.ticks_ms()

    if _cliente is not None:

        if not _wifi.isconnected():

            perder_conexion(
                "Wi-Fi desconectado"
            )

    if _cliente is None:

        if time.ticks_diff(
            ahora, _ultimo_intento
        ) >= INTERVALO_RECONEXION:

            _ultimo_intento = ahora

            print("[MQTT] Intentando conexion...")

            conectar_mqtt()

        return

    try:

        _cliente.check_msg()

        if time.ticks_diff(
            ahora, _ultimo_ping
        ) >= INTERVALO_PING:

            _cliente.ping()

            _ultimo_ping = ahora

    except Exception as error:

        perder_conexion(error)


# ==========================================
# DESCONECTAR
# ==========================================

def desconectar_mqtt(cliente=None):

    global _cliente

    if _cliente is not None:

        try:

            _cliente.disconnect()

        except Exception:

            try:
                _cliente.sock.close()
            except Exception:
                pass

    _cliente = None
