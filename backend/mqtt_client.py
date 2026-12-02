
# ==========================================
# SMART WASTE MANAGEMENT
# CLIENTE MQTT DEL BACKEND
# ==========================================

# Recibe, valida y almacena los mensajes
# enviados por el contenedor inteligente.
#
# Implementa procesamiento de telemetria
# resiliente, prevencion de duplicados y
# recuperacion de lecturas historicas.

import json
import ssl

import paho.mqtt.client as mqtt

from config import (
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_USER,
    MQTT_PASSWORD,
    MQTT_CLIENT_ID,
    MQTT_CERT,
    TOPIC_DATOS,
    TOPIC_COMANDOS
)

from models import Lectura, Evento


# ==========================================
# CLASE CLIENTE MQTT
# ==========================================

class ClienteMQTT:

    def __init__(self, base_datos):

        self.base_datos = base_datos

        self.conectado = False
        self.ultima_lectura = None
        self.thingspeak = None

        # Configuracion de sesion persistente.
        #
        # Permite que el broker conserve la
        # suscripcion y mensajes QoS 1 pendientes
        # durante desconexiones del backend,
        # segun la configuracion del broker.

        self.cliente = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=MQTT_CLIENT_ID,
            protocol=mqtt.MQTTv311,
            clean_session=False
        )

        self.cliente.username_pw_set(
            MQTT_USER,
            MQTT_PASSWORD
        )

        # Configuracion de seguridad TLS.

        self.cliente.tls_set(
            ca_certs=str(MQTT_CERT),
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLS_CLIENT
        )

        self.cliente.tls_insecure_set(False)

        # Reconexion automatica.

        self.cliente.reconnect_delay_set(
            min_delay=5,
            max_delay=60
        )

        # Registro de callbacks.

        self.cliente.on_connect = self.al_conectar
        self.cliente.on_disconnect = self.al_desconectar
        self.cliente.on_message = self.al_recibir
        self.cliente.on_subscribe = self.al_suscribir


    # ======================================
    # VINCULAR SERVICIO THINGSPEAK
    # ======================================

    def vincular_thingspeak(self, servicio):

        self.thingspeak = servicio


    # ======================================
    # CONEXION ESTABLECIDA
    # ======================================

    def al_conectar(
        self,
        cliente,
        userdata,
        flags,
        reason_code,
        properties
    ):

        if reason_code == 0:

            self.conectado = True

            print(
                "[MQTT] Conexion establecida con EMQX Cloud"
            )

            # Verificar si existe una sesion
            # anterior almacenada en el broker.

            if flags.session_present:

                print(
                    "[MQTT] Sesion persistente recuperada"
                )

            else:

                print(
                    "[MQTT] Nueva sesion establecida"
                )

            # Suscripcion con QoS 1 para recibir
            # las lecturas con confirmacion MQTT.

            cliente.subscribe(
                TOPIC_DATOS,
                qos=1
            )

        else:

            self.conectado = False

            print(
                "[MQTT] Conexion rechazada:",
                reason_code
            )


    # ======================================
    # CONFIRMACION DE SUSCRIPCION
    # ======================================

    def al_suscribir(
        self,
        cliente,
        userdata,
        mid,
        reason_code_list,
        properties
    ):

        if any(
            codigo.is_failure
            for codigo in reason_code_list
        ):

            print(
                "[MQTT] Suscripcion rechazada"
            )

        else:

            print(
                "[MQTT] Suscrito a:",
                TOPIC_DATOS
            )

            for codigo in reason_code_list:

                print(
                    "[MQTT] QoS concedido:",
                    codigo.value
                )

            print(
                "[SISTEMA] Esperando datos del contenedor...\n"
            )


    # ======================================
    # DESCONEXION
    # ======================================

    def al_desconectar(
        self,
        cliente,
        userdata,
        disconnect_flags,
        reason_code,
        properties
    ):

        self.conectado = False

        if reason_code != 0:

            print(
                "[MQTT] Conexion perdida:",
                reason_code
            )

            print(
                "[MQTT] Esperando reconexion automatica"
            )

        else:

            print(
                "[MQTT] Cliente desconectado"
            )


    # ======================================
    # RECEPCION DE MENSAJES
    # ======================================

    def al_recibir(
        self,
        cliente,
        userdata,
        mensaje
    ):

        try:

            datos = json.loads(
                mensaje.payload.decode("utf-8")
            )

            if not isinstance(datos, dict):

                raise ValueError(
                    "Formato JSON invalido"
                )

            tipo = datos.get(
                "tipo",
                "lectura"
            )

            if tipo == "respuesta":

                self.procesar_respuesta(datos)

            elif tipo == "estado":

                self.procesar_estado(datos)

            elif tipo == "lectura":

                self.procesar_lectura(datos)

            else:

                print(
                    "[MQTT] Tipo de mensaje desconocido:",
                    tipo
                )

        except Exception as error:

            print(
                "[ERROR] Procesando mensaje:",
                error
            )


    # ======================================
    # PROCESAR LECTURAS DE SENSORES
    # ======================================

    def procesar_lectura(self, datos):

        # Crear objeto Lectura utilizando
        # los datos recibidos mediante MQTT.

        lectura = Lectura.desde_mqtt(datos)

        # Validar mediciones y atributos
        # de telemetria resiliente.

        lectura.validar()

        # Almacenar lectura en SQLite.
        #
        # La base de datos verifica si el
        # identificador original ya existe.

        id_lectura = self.base_datos.guardar_lectura(
            lectura.convertir_diccionario(),
            lectura.id_contenedor
        )

        # ==================================
        # CONTROL DE MENSAJES DUPLICADOS
        # ==================================

        if id_lectura is None:

            print(
                "[MQTT] Mensaje duplicado descartado"
            )

            return

        # Mostrar lectura almacenada.

        self.mostrar_lectura(
            lectura,
            id_lectura
        )

        # ==================================
        # PROCESAR LECTURAS RECUPERADAS
        # ==================================

        if lectura.es_recuperada():

            print(
                "[RESILIENCIA] Lectura historica recuperada"
            )

            print(
                "[RESILIENCIA] ID original:",
                lectura.id_lectura_origen
            )

            if lectura.tiene_hora_original():

                print(
                    "[RESILIENCIA] Timestamp original:",
                    lectura.timestamp,
                    "UTC"
                )

            else:

                print(
                    "[RESILIENCIA] Sin timestamp original"
                )

                print(
                    "[RESILIENCIA] Se utiliza hora de recepcion"
                )

            print(
                "[RESILIENCIA] Registro historico almacenado"
            )

            # Las lecturas recuperadas se
            # conservan en SQLite, pero no
            # modifican el estado actual.
            #
            # No generan alertas actuales ni
            # actualizaciones de ThingSpeak.

            return

        # ==================================
        # CONTROL DE LECTURAS ANTIGUAS
        # ==================================

        # Evitar que una lectura recibida
        # fuera de orden reemplace una lectura
        # actual con timestamp posterior.

        if self.ultima_lectura is not None:

            timestamp_anterior = (
                self.ultima_lectura.timestamp
            )

            timestamp_actual = lectura.timestamp

            if (
                timestamp_anterior is not None
                and timestamp_actual is not None
                and timestamp_actual < timestamp_anterior
            ):

                print(
                    "[MQTT] Lectura antigua almacenada"
                )

                print(
                    "[MQTT] Estado actual conservado"
                )

                return

        # ==================================
        # PROCESAR LECTURAS ACTUALES
        # ==================================

        # Detectar y registrar eventos.

        self.detectar_eventos(lectura)

        # Actualizar ultima lectura actual.

        self.ultima_lectura = lectura

        # Actualizar datos para ThingSpeak.

        if self.thingspeak is not None:

            self.thingspeak.actualizar_lectura(
                lectura.convertir_diccionario()
            )


    # ======================================
    # PROCESAR CONSULTA DE ESTADO
    # ======================================

    def procesar_estado(self, datos):

        lectura = Lectura.desde_mqtt(datos)

        lectura.validar()

        evento = Evento(
            tipo_evento="CONSULTA",
            descripcion="Consulta remota del estado",
            comando="estado",
            resultado=lectura.estado,
            id_contenedor=lectura.id_contenedor
        )

        self.guardar_evento(evento)

        print(
            "[MQTT] Respuesta de consulta recibida"
        )

        print(
            "[CONTENEDOR] Estado:",
            lectura.estado
        )


    # ======================================
    # PROCESAR RESPUESTAS DE COMANDOS
    # ======================================

    def procesar_respuesta(self, datos):

        comando = datos.get("comando")

        resultado = datos.get("resultado")

        evento = Evento(
            tipo_evento="COMANDO_REMOTO",
            descripcion="Respuesta de comando remoto",
            comando=comando,
            resultado=str(resultado)
        )

        self.guardar_evento(evento)

        print(
            "[COMANDO] Accion:",
            comando
        )

        print(
            "[COMANDO] Resultado:",
            resultado
        )


    # ======================================
    # DETECTAR EVENTOS DEL CONTENEDOR
    # ======================================

    def detectar_eventos(self, lectura):

        anterior = self.ultima_lectura

        # Registrar el estado inicial.

        if anterior is None:

            evento = Evento(
                tipo_evento="ESTADO_INICIAL",
                descripcion=(
                    "Estado inicial: " + lectura.estado
                ),
                id_contenedor=lectura.id_contenedor
            )

            self.guardar_evento(evento)

            return

        # Detectar cambios de estado.

        if anterior.estado != lectura.estado:

            tipo_evento = (
                "ALERTA"
                if lectura.requiere_atencion()
                else "CAMBIO_ESTADO"
            )

            evento = Evento(
                tipo_evento=tipo_evento,
                descripcion=(
                    anterior.estado
                    + " -> "
                    + lectura.estado
                ),
                id_contenedor=lectura.id_contenedor
            )

            self.guardar_evento(evento)

        # Detectar apertura o cierre de tapa.

        if anterior.tapa_abierta != lectura.tapa_abierta:

            descripcion = (
                "Tapa abierta"
                if lectura.tapa_abierta
                else "Tapa cerrada"
            )

            evento = Evento(
                tipo_evento="TAPA",
                descripcion=descripcion,
                id_contenedor=lectura.id_contenedor
            )

            self.guardar_evento(evento)

        # Detectar inicio de movimiento.

        if lectura.movimiento and not anterior.movimiento:

            evento = Evento(
                tipo_evento="MOVIMIENTO",
                descripcion="Movimiento detectado",
                id_contenedor=lectura.id_contenedor
            )

            self.guardar_evento(evento)


    # ======================================
    # ALMACENAR EVENTOS
    # ======================================

    def guardar_evento(self, evento):

        id_evento = self.base_datos.registrar_evento(
            tipo_evento=evento.tipo_evento,
            descripcion=evento.descripcion,
            comando=evento.comando,
            resultado=evento.resultado,
            id_contenedor=evento.id_contenedor
        )

        print(
            "[EVENTO #{}] {}".format(
                id_evento,
                evento.descripcion
            )
        )


    # ======================================
    # MOSTRAR LECTURA EN CONSOLA
    # ======================================

    def mostrar_lectura(self, lectura, id_lectura):

        llenado = (
            "{:.2f}%".format(lectura.llenado)
            if lectura.llenado is not None
            else "SIN LECTURA"
        )

        temperatura = (
            "{:.1f} C".format(lectura.temperatura)
            if lectura.temperatura is not None
            else "SIN LECTURA"
        )

        humedad = (
            "{:.1f}%".format(lectura.humedad)
            if lectura.humedad is not None
            else "SIN LECTURA"
        )

        tipo_lectura = (
            "RECUPERADA"
            if lectura.es_recuperada()
            else "NORMAL"
        )

        print(
            "[BD] Lectura #{} | {} | {} | "
            "Llenado: {} | Temperatura: {} | "
            "Humedad: {}".format(
                id_lectura,
                tipo_lectura,
                lectura.estado,
                llenado,
                temperatura,
                humedad
            )
        )


    # ======================================
    # ENVIAR COMANDOS REMOTOS
    # ======================================

    def enviar_comando(self, comando):

        if comando not in (
            "estado",
            "abrir",
            "cerrar"
        ):

            print(
                "[MQTT] Comando invalido"
            )

            return False

        if not self.conectado:

            print(
                "[MQTT] No existe conexion activa"
            )

            return False

        mensaje = json.dumps({
            "comando": comando
        })

        # Los comandos conservan QoS 0.
        #
        # No se modifica el mecanismo de
        # control remoto previamente validado.

        resultado = self.cliente.publish(
            TOPIC_COMANDOS,
            mensaje,
            qos=0
        )

        if resultado.rc == mqtt.MQTT_ERR_SUCCESS:

            print(
                "[MQTT] Comando encolado:",
                comando
            )

            return True

        print(
            "[MQTT] Error enviando comando"
        )

        return False


    # ======================================
    # INICIAR CLIENTE MQTT
    # ======================================

    def iniciar(self):

        print(
            "[MQTT] Conectando con EMQX Cloud..."
        )

        print(
            "[MQTT] Telemetria resiliente habilitada"
        )

        print(
            "[MQTT] Prevencion de duplicados habilitada"
        )

        self.cliente.connect_async(
            MQTT_BROKER,
            MQTT_PORT,
            keepalive=60
        )

        self.cliente.loop_forever(
            retry_first_connection=True
        )


    # ======================================
    # DETENER CLIENTE MQTT
    # ======================================

    def detener(self):

        self.cliente.disconnect()
