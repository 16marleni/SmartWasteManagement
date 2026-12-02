
# ==========================================
# SMART WASTE MANAGEMENT
# SERVICIO MQTT DEL DASHBOARD
# ==========================================

# Permite enviar comandos remotos al
# contenedor inteligente mediante EMQX Cloud.

import sys
import json
import ssl
import uuid
import threading

from pathlib import Path

import paho.mqtt.client as mqtt


# ==========================================
# ACCESO A LA CONFIGURACION DEL BACKEND
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

BACKEND_DIR = BASE_DIR / "backend"

sys.path.insert(0, str(BACKEND_DIR))

from config import (
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_USER,
    MQTT_PASSWORD,
    MQTT_CERT,
    TOPIC_COMANDOS
)


# ==========================================
# CLASE SERVICIO MQTT
# ==========================================

class MQTTService:

    def __init__(self):

        self.broker = MQTT_BROKER
        self.puerto = MQTT_PORT
        self.usuario = MQTT_USER
        self.password = MQTT_PASSWORD
        self.certificado = MQTT_CERT
        self.topico = TOPIC_COMANDOS


    # ======================================
    # CREAR CLIENTE MQTT
    # ======================================

    def crear_cliente(self):

        client_id = (
            "swm_dashboard_" + uuid.uuid4().hex[:8]
        )

        cliente = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            protocol=mqtt.MQTTv311
        )

        cliente.username_pw_set(
            self.usuario,
            self.password
        )

        cliente.tls_set(
            ca_certs=str(self.certificado),
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLS_CLIENT
        )

        cliente.tls_insecure_set(False)

        return cliente


    # ======================================
    # ENVIAR COMANDO REMOTO
    # ======================================

    def enviar_comando(self, comando):

        comandos_validos = (
            "abrir",
            "cerrar",
            "estado"
        )

        if comando not in comandos_validos:

            return {
                "exito": False,
                "mensaje": "Comando invalido"
            }

        cliente = None

        conexion_lista = threading.Event()

        estado_conexion = {
            "aceptada": False,
            "motivo": ""
        }

        def al_conectar(
            cliente,
            userdata,
            flags,
            reason_code,
            properties
        ):

            estado_conexion["aceptada"] = (
                reason_code == 0
            )

            estado_conexion["motivo"] = str(
                reason_code
            )

            conexion_lista.set()

        try:

            cliente = self.crear_cliente()

            cliente.on_connect = al_conectar

            cliente.connect_timeout = 10

            cliente.connect(
                self.broker,
                self.puerto,
                keepalive=30
            )

            cliente.loop_start()

            if not conexion_lista.wait(timeout=10):

                raise TimeoutError(
                    "Tiempo de conexion agotado"
                )

            if not estado_conexion["aceptada"]:

                raise ConnectionError(
                    estado_conexion["motivo"]
                )

            mensaje = json.dumps({
                "comando": comando
            })

            resultado = cliente.publish(
                self.topico,
                mensaje,
                qos=0
            )

            if resultado.rc != mqtt.MQTT_ERR_SUCCESS:

                raise ConnectionError(
                    "No se pudo publicar el comando"
                )

            resultado.wait_for_publish(timeout=5)

            if not resultado.is_published():

                raise TimeoutError(
                    "No se completo la publicacion"
                )

            return {
                "exito": True,
                "comando": comando,
                "mensaje": (
                    "Comando enviado: " + comando
                )
            }

        except Exception as error:

            return {
                "exito": False,
                "comando": comando,
                "mensaje": str(error)
            }

        finally:

            if cliente is not None:

                cliente.disconnect()

                cliente.loop_stop()


    # ======================================
    # ABRIR TAPA
    # ======================================

    def abrir_tapa(self):

        return self.enviar_comando("abrir")


    # ======================================
    # CERRAR TAPA
    # ======================================

    def cerrar_tapa(self):

        return self.enviar_comando("cerrar")


    # ======================================
    # CONSULTAR ESTADO
    # ======================================

    def consultar_estado(self):

        return self.enviar_comando("estado")


# ==========================================
# PRUEBA INDEPENDIENTE DEL MODULO
# ==========================================

if __name__ == "__main__":

    servicio = MQTTService()

    print("\n========================================")
    print("        SMART WASTE MANAGEMENT")
    print("           SERVICIO MQTT")
    print("========================================")

    print("\n1. Abrir tapa")
    print("2. Cerrar tapa")
    print("3. Consultar estado")
    print("0. Salir")

    opcion = input(
        "\nSeleccione una opcion: "
    ).strip()

    if opcion == "1":

        resultado = servicio.abrir_tapa()

    elif opcion == "2":

        resultado = servicio.cerrar_tapa()

    elif opcion == "3":

        resultado = servicio.consultar_estado()

    elif opcion == "0":

        resultado = {
            "mensaje": "Prueba finalizada"
        }

    else:

        resultado = {
            "mensaje": "Opcion invalida"
        }

    print("\n[RESULTADO]")
    print(resultado)
