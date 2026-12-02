
# ==========================================
# SMART WASTE MANAGEMENT
# SERVICIO DE THINGSPEAK
# ==========================================

# Integra el sistema IoT con ThingSpeak para
# monitoreo en la nube y control remoto
# mediante TalkBack.

import time
import threading
import requests

from config import (
    THINGSPEAK_ENABLED,
    THINGSPEAK_CHANNEL_ID,
    THINGSPEAK_WRITE_API_KEY,
    THINGSPEAK_READ_API_KEY,
    THINGSPEAK_UPDATE_INTERVAL,
    THINGSPEAK_URL,
    TALKBACK_ID,
    TALKBACK_API_KEY,
    TALKBACK_CHECK_INTERVAL
)


# ==========================================
# CLASE SERVICIO THINGSPEAK
# ==========================================

class ThingSpeakService:

    def __init__(self, cliente_mqtt=None):

        self.cliente_mqtt = cliente_mqtt

        self.habilitado = THINGSPEAK_ENABLED

        self.ultima_lectura = None

        self.ultimo_envio = 0

        self.ultima_consulta = 0

        self.hilo = None

        self.bloqueo = threading.Lock()

        self.detencion = threading.Event()

        self.lectura_pendiente = False

        self.version_lectura = 0

        self.comando_pendiente = None

        self.sesion = requests.Session()

        self.estados = {
            "DISPONIBLE": 0,
            "CASI LLENO": 1,
            "LLENO": 2,
            "ERROR": 3
        }


    # ======================================
    # VALIDAR CONFIGURACION
    # ======================================

    def validar_configuracion(self):

        if not self.habilitado:

            print("[THINGSPEAK] Servicio deshabilitado")

            return False

        if not THINGSPEAK_CHANNEL_ID:

            print("[THINGSPEAK] Channel ID no configurado")

            return False

        if not THINGSPEAK_WRITE_API_KEY:

            print("[THINGSPEAK] Write API Key no configurada")

            return False

        return True


    # ======================================
    # RECIBIR LECTURA DEL BACKEND
    # ======================================

    def actualizar_lectura(self, datos):

        with self.bloqueo:

            self.ultima_lectura = datos.copy()

            self.lectura_pendiente = True

            self.version_lectura += 1


    # ======================================
    # PREPARAR DATOS PARA THINGSPEAK
    # ======================================

    def preparar_datos(self, lectura):

        estado = self.estados.get(
            lectura.get("estado"),
            3
        )

        datos = {
            "api_key": THINGSPEAK_WRITE_API_KEY,

            "field1": lectura.get("llenado"),

            "field2": lectura.get("temperatura"),

            "field3": lectura.get("humedad"),

            "field4": lectura.get("distancia"),

            "field5": int(
                bool(lectura.get("movimiento"))
            ),

            "field6": int(
                bool(lectura.get("tapa_abierta"))
            ),

            "field7": estado
        }

        # No enviar valores nulos.

        return {
            clave: valor
            for clave, valor in datos.items()
            if valor is not None
        }


    # ======================================
    # PUBLICAR DATOS EN LA NUBE
    # ======================================

    def publicar_lectura(self, lectura):

        datos = self.preparar_datos(lectura)

        try:

            respuesta = self.sesion.post(
                f"{THINGSPEAK_URL}/update.json",
                data=datos,
                timeout=10
            )

            respuesta.raise_for_status()

            resultado = respuesta.json()

            if isinstance(resultado, dict):

                id_entrada = resultado.get(
                    "entry_id", 0
                )

            else:

                id_entrada = int(resultado or 0)

            if id_entrada > 0:

                print(
                    f"[THINGSPEAK] Entrada #{id_entrada}"
                    " publicada correctamente"
                )

                return True

            print(
                "[THINGSPEAK] Actualizacion no aceptada"
            )

            return False

        except requests.RequestException:

            print(
                "[THINGSPEAK] Error de comunicacion "
                "al publicar datos"
            )

            return False

        except (ValueError, TypeError):

            print(
                "[THINGSPEAK] Respuesta no valida"
            )

            return False


    # ======================================
    # CONSULTAR ULTIMA LECTURA EN LA NUBE
    # ======================================

    def consultar_canal(self):

        try:

            url = (
                f"{THINGSPEAK_URL}/channels/"
                f"{THINGSPEAK_CHANNEL_ID}/feeds/last.json"
            )

            respuesta = self.sesion.get(
                url,
                params={
                    "api_key": THINGSPEAK_READ_API_KEY
                },
                timeout=10
            )

            respuesta.raise_for_status()

            return respuesta.json()

        except (requests.RequestException, ValueError):

            print(
                "[THINGSPEAK] No se pudo consultar "
                "el canal"
            )

            return None


    # ======================================
    # CONSULTAR COMANDOS DE TALKBACK
    # ======================================

    def consultar_comando(self):

        if not TALKBACK_ID or not TALKBACK_API_KEY:

            return None

        try:

            url = (
                f"{THINGSPEAK_URL}/talkbacks/"
                f"{TALKBACK_ID}/commands/execute"
            )

            respuesta = self.sesion.post(
                url,
                data={
                    "api_key": TALKBACK_API_KEY
                },
                timeout=10
            )

            respuesta.raise_for_status()

            comando = respuesta.text.strip().lower()

            if not comando:

                return None

            if comando not in (
                "abrir",
                "cerrar",
                "estado"
            ):

                print(
                    "[TALKBACK] Comando no permitido"
                )

                return None

            print(
                f"[TALKBACK] Comando recibido: {comando}"
            )

            return comando

        except requests.RequestException:

            print(
                "[TALKBACK] Error consultando comandos"
            )

            return None


    # ======================================
    # ENVIAR COMANDO MEDIANTE MQTT
    # ======================================

    def ejecutar_comando(self, comando):

        if self.cliente_mqtt is None:

            print(
                "[TALKBACK] Cliente MQTT no disponible"
            )

            return False

        if not self.cliente_mqtt.conectado:

            return False

        resultado = self.cliente_mqtt.enviar_comando(
            comando
        )

        if resultado:

            print(
                f"[TALKBACK] Comando enviado a MQTT: "
                f"{comando}"
            )

            return True

        print(
            "[TALKBACK] No se pudo enviar el comando"
        )

        return False


    # ======================================
    # PROCESAR PUBLICACION PERIODICA
    # ======================================

    def procesar_publicacion(self):

        ahora = time.monotonic()

        if (
            ahora - self.ultimo_envio
            < THINGSPEAK_UPDATE_INTERVAL
        ):

            return

        with self.bloqueo:

            if not self.lectura_pendiente:

                return

            lectura = self.ultima_lectura.copy()

            version = self.version_lectura

        self.ultimo_envio = ahora

        resultado = self.publicar_lectura(
            lectura
        )

        if resultado:

            with self.bloqueo:

                if version == self.version_lectura:

                    self.lectura_pendiente = False


    # ======================================
    # PROCESAR CONTROL REMOTO
    # ======================================

    def procesar_control_remoto(self):

        ahora = time.monotonic()

        if (
            ahora - self.ultima_consulta
            < TALKBACK_CHECK_INTERVAL
        ):

            return

        self.ultima_consulta = ahora

        # No retirar comandos de TalkBack
        # mientras MQTT este desconectado.

        if self.cliente_mqtt is None:

            return

        if not self.cliente_mqtt.conectado:

            return

        # Consultar un nuevo comando solamente
        # cuando no exista uno pendiente.

        if self.comando_pendiente is None:

            self.comando_pendiente = (
                self.consultar_comando()
            )

        if self.comando_pendiente is not None:

            resultado = self.ejecutar_comando(
                self.comando_pendiente
            )

            if resultado:

                self.comando_pendiente = None


    # ======================================
    # CICLO INDEPENDIENTE DEL SERVICIO
    # ======================================

    def ejecutar(self):

        print("[THINGSPEAK] Servicio iniciado")

        print(
            "[THINGSPEAK] Canal:",
            THINGSPEAK_CHANNEL_ID
        )

        print(
            "[THINGSPEAK] Intervalo de publicacion:",
            THINGSPEAK_UPDATE_INTERVAL,
            "segundos"
        )

        print(
            "[TALKBACK] Intervalo de consulta:",
            TALKBACK_CHECK_INTERVAL,
            "segundos"
        )

        try:

            while not self.detencion.is_set():

                try:

                    self.procesar_publicacion()

                    self.procesar_control_remoto()

                except Exception as error:

                    print(
                        "[THINGSPEAK] Error interno:",
                        type(error).__name__
                    )

                self.detencion.wait(0.5)

        finally:

            self.sesion.close()

            print("[THINGSPEAK] Servicio detenido")


    # ======================================
    # INICIAR SERVICIO
    # ======================================

    def iniciar(self):

        if not self.validar_configuracion():

            return False

        if self.hilo is not None:

            if self.hilo.is_alive():

                return True

        self.detencion.clear()

        self.hilo = threading.Thread(
            target=self.ejecutar,
            name="ThingSpeakService",
            daemon=True
        )

        self.hilo.start()

        return True


    # ======================================
    # DETENER SERVICIO
    # ======================================

    def detener(self):

        self.detencion.set()

        if self.hilo is not None:

            self.hilo.join(timeout=25)


# ==========================================
# PRUEBA INDEPENDIENTE DEL SERVICIO
# ==========================================

if __name__ == "__main__":

    print("\n========================================")
    print("        SMART WASTE MANAGEMENT")
    print("        SERVICIO THINGSPEAK")
    print("========================================")

    from database import Database

    servicio = ThingSpeakService()

    if servicio.validar_configuracion():

        base_datos = Database()

        base_datos.inicializar()

        lecturas = base_datos.consultar_lecturas(1)

        if lecturas:

            lectura = lecturas[0]

            print("\n[PRUEBA] Ultima lectura de SQLite")

            print("Llenado:", lectura["llenado"], "%")

            print("Temperatura:", lectura["temperatura"])

            print("Humedad:", lectura["humedad"], "%")

            print("Estado:", lectura["estado"])

            print("\n[PRUEBA] Publicando en ThingSpeak...")

            resultado = servicio.publicar_lectura(
                lectura
            )

            if resultado:

                print(
                    "[PRUEBA] Publicacion exitosa"
                )

                datos = servicio.consultar_canal()

                if datos:

                    print("\n[CANAL] Ultima entrada")

                    print(
                        "ID:",
                        datos.get("entry_id")
                    )

                    print(
                        "Llenado:",
                        datos.get("field1")
                    )

                    print(
                        "Temperatura:",
                        datos.get("field2")
                    )

                    print(
                        "Humedad:",
                        datos.get("field3")
                    )

                    print(
                        "Estado:",
                        datos.get("field7")
                    )

            else:

                print(
                    "[PRUEBA] Publicacion no completada"
                )

        else:

            print(
                "[PRUEBA] No existen lecturas en SQLite"
            )

    servicio.sesion.close()

    print("\n[SERVICIO] Prueba finalizada")
