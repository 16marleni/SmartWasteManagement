# ==========================================
# SMART WASTE MANAGEMENT
# MODULO DE TELEMETRIA
# ==========================================

# Gestiona la identificacion de las lecturas,
# timestamps, almacenamiento local y reenvio
# de informacion mediante MQTT.

import time
import machine
import ubinascii
import random
import ujson
import os

from mqtt_client import (
    mqtt_conectado,
    publicar_datos,
    hora_sincronizada
)

from storage import (
    guardar_lectura_pendiente,
    obtener_primera_pendiente,
    eliminar_primera_pendiente,
    hay_pendientes
)


# ==========================================
# CONFIGURACION DE TELEMETRIA
# ==========================================

ID_DISPOSITIVO = ubinascii.hexlify(
    machine.unique_id()
).decode()

ARCHIVO_SESION = "sesion.txt"

ARCHIVO_SESION_TEMPORAL = "sesion_temporal.txt"

ID_SESION = None

contador_lecturas = 0

INTERVALO_REENVIO = 1000

MAX_REENVIOS_POR_CICLO = 3

ultimo_reenvio = time.ticks_ms()


# ==========================================
# CONTADOR PERSISTENTE DE SESIONES
# ==========================================

def obtener_numero_sesion():

    numero = 0

    try:

        with open(ARCHIVO_SESION, "r") as archivo:

            numero = int(archivo.read().strip())

            if numero < 0:

                raise ValueError(
                    "Contador de sesion invalido"
                )

    except OSError as error:

        if error.args[0] != 2:

            print(
                "[TELEMETRIA] Error leyendo sesion:",
                error
            )

            return None

    except ValueError as error:

        print(
            "[TELEMETRIA] Archivo de sesion invalido:",
            error
        )

        return None

    numero += 1

    try:

        with open(
            ARCHIVO_SESION_TEMPORAL,
            "w"
        ) as archivo:

            archivo.write(str(numero))

        os.rename(
            ARCHIVO_SESION_TEMPORAL,
            ARCHIVO_SESION
        )

        print(
            "[TELEMETRIA] Numero de sesion:",
            numero
        )

        return numero

    except OSError as error:

        print(
            "[TELEMETRIA] Error guardando sesion:",
            error
        )

        return None


# ==========================================
# INICIALIZAR IDENTIFICADOR DE SESION
# ==========================================

def inicializar_sesion():

    global ID_SESION

    if ID_SESION is not None:

        return ID_SESION

    numero_sesion = obtener_numero_sesion()

    if numero_sesion is None:

        numero_sesion = "NA"

        print(
            "[TELEMETRIA] Advertencia: "
            "contador persistente no disponible"
        )

    tiempo_inicio = time.time()

    ticks_inicio = time.ticks_us()

    componente_aleatorio = "{:08x}{:08x}".format(
        random.getrandbits(32),
        random.getrandbits(32)
    )

    ID_SESION = "v2-{}-{}-{}-{}".format(
        numero_sesion,
        tiempo_inicio,
        ticks_inicio,
        componente_aleatorio
    )

    print(
        "[TELEMETRIA] ID dispositivo:",
        ID_DISPOSITIVO
    )

    print(
        "[TELEMETRIA] ID sesion:",
        ID_SESION
    )

    print(
        "[TELEMETRIA] Hora sincronizada:",
        hora_sincronizada()
    )

    if (
        numero_sesion == "NA"
        and not hora_sincronizada()
    ):

        print(
            "[TELEMETRIA] Advertencia: "
            "identificadores sin garantia "
            "de unicidad entre reinicios"
        )

    return ID_SESION


# ==========================================
# GENERAR IDENTIFICADOR DE LECTURA
# ==========================================

def generar_id_lectura():

    global contador_lecturas

    if ID_SESION is None:

        inicializar_sesion()

    contador_lecturas += 1

    return "{}_{}_{}".format(
        ID_DISPOSITIVO,
        ID_SESION,
        contador_lecturas
    )


# ==========================================
# OBTENER TIMESTAMP ORIGINAL
# ==========================================

def obtener_timestamp():

    if not hora_sincronizada():

        return None

    fecha = time.gmtime()

    return (
        "{:04d}-{:02d}-{:02d}T"
        "{:02d}:{:02d}:{:02d}Z"
    ).format(
        fecha[0],
        fecha[1],
        fecha[2],
        fecha[3],
        fecha[4],
        fecha[5]
    )


# ==========================================
# PREPARAR LECTURA DE TELEMETRIA
# ==========================================

def preparar_lectura(datos):

    lectura = datos.copy()

    lectura["tipo"] = "lectura"

    lectura["id_lectura"] = generar_id_lectura()

    lectura["id_dispositivo"] = ID_DISPOSITIVO

    lectura["timestamp"] = obtener_timestamp()

    lectura["recuperada"] = False

    print(
        "[TELEMETRIA] ID lectura:",
        lectura["id_lectura"]
    )

    return lectura


# ==========================================
# ENVIAR O ALMACENAR LECTURA
# ==========================================

def enviar_lectura(datos):

    lectura = preparar_lectura(datos)

    try:

        # Si existen lecturas pendientes,
        # conservar el orden cronologico.

        if hay_pendientes():

            return guardar_lectura_pendiente(
                lectura
            )

        # Intentar publicar cuando exista
        # una conexion MQTT disponible.

        if mqtt_conectado():

            mensaje = ujson.dumps(lectura)

            if publicar_datos(
                None,
                mensaje,
                qos=1
            ):

                print(
                    "[TELEMETRIA] Lectura confirmada"
                )

                return True

        # Si no existe conexion o falla el envio,
        # almacenar la lectura localmente.

        print(
            "[TELEMETRIA] Guardando lectura pendiente"
        )

        return guardar_lectura_pendiente(
            lectura
        )

    except Exception as error:

        print(
            "[TELEMETRIA] Error de envio:",
            error
        )

        return guardar_lectura_pendiente(
            lectura
        )


# ==========================================
# REENVIAR LECTURAS PENDIENTES
# ==========================================

def reenviar_pendientes():

    global ultimo_reenvio

    ahora = time.ticks_ms()

    if time.ticks_diff(
        ahora,
        ultimo_reenvio
    ) < INTERVALO_REENVIO:

        return False

    ultimo_reenvio = ahora

    if not mqtt_conectado():

        return False

    recuperadas = 0

    try:

        for _ in range(MAX_REENVIOS_POR_CICLO):

            if not mqtt_conectado():

                break

            if not hay_pendientes():

                break

            lectura = obtener_primera_pendiente()

            if lectura is None:

                print(
                    "[TELEMETRIA] Registro no recuperado"
                )

                break

            # Conservar el identificador y timestamp
            # original de la lectura almacenada.

            lectura["recuperada"] = True

            mensaje = ujson.dumps(lectura)

            print(
                "[TELEMETRIA] Reenviando lectura pendiente"
            )

            print(
                "[TELEMETRIA] ID original:",
                lectura["id_lectura"]
            )

            if not publicar_datos(
                None,
                mensaje,
                qos=1
            ):

                print(
                    "[TELEMETRIA] Reenvio pendiente"
                )

                break

            print(
                "[TELEMETRIA] Reenvio confirmado"
            )

            # Eliminar solamente despues de PUBACK.

            if not eliminar_primera_pendiente():

                print(
                    "[TELEMETRIA] Error eliminando registro"
                )

                break

            recuperadas += 1

            print(
                "[TELEMETRIA] Recuperacion exitosa"
            )

        if recuperadas > 0:

            print(
                "[TELEMETRIA] Lecturas recuperadas:",
                recuperadas
            )

            if not hay_pendientes():

                print(
                    "[STORAGE] Todas las lecturas recuperadas"
                )

                print(
                    "[STORAGE] Cola de pendientes vacia"
                )

        return recuperadas > 0

    except Exception as error:

        print(
            "[TELEMETRIA] Error de recuperacion:",
            error
        )

        return False