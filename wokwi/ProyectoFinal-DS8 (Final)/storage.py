
# ==========================================
# SMART WASTE MANAGEMENT
# MODULO DE ALMACENAMIENTO RESILIENTE
# ==========================================

# Almacena lecturas pendientes en un archivo
# local para reenviarlas al recuperar MQTT.
#
# Utiliza una estructura FIFO:
# primero en entrar, primero en salir.
#
# Procesa los registros linea por linea
# para reducir el consumo de memoria RAM.

import ujson
import os

ARCHIVO_PENDIENTES = "lecturas_pendientes.jsonl"
ARCHIVO_TEMPORAL = "lecturas_temporal.jsonl"

MAX_LECTURAS_PENDIENTES = 300


# ==========================================
# CONTAR LECTURAS PENDIENTES
# ==========================================

def contar_pendientes():

    cantidad = 0

    try:

        with open(ARCHIVO_PENDIENTES, "r") as archivo:

            for linea in archivo:

                if linea.strip():
                    cantidad += 1

    except OSError as error:

        if error.args[0] != 2:
            raise

    return cantidad


# ==========================================
# RECUPERAR PRIMERA LECTURA
# ==========================================

def obtener_primera_pendiente():

    try:

        with open(ARCHIVO_PENDIENTES, "r") as archivo:

            for linea in archivo:

                linea = linea.strip()

                if linea:

                    try:

                        return ujson.loads(linea)

                    except ValueError:

                        print("[STORAGE] Registro JSON invalido")

                        return None

    except OSError as error:

        if error.args[0] != 2:
            raise

    return None


# ==========================================
# ELIMINAR PRIMERA LECTURA
# ==========================================

def eliminar_primera_pendiente():

    eliminada = False
    restantes = 0

    try:

        with open(ARCHIVO_PENDIENTES, "r") as origen:

            with open(ARCHIVO_TEMPORAL, "w") as destino:

                for linea in origen:

                    if not linea.strip():
                        continue

                    if not eliminada:

                        eliminada = True

                        continue

                    destino.write(linea)

                    if not linea.endswith("\n"):
                        destino.write("\n")

                    restantes += 1

        if not eliminada:

            os.remove(ARCHIVO_TEMPORAL)

            return False

        # Sustituir el archivo original
        # solamente cuando termine la escritura.

        os.rename(
            ARCHIVO_TEMPORAL,
            ARCHIVO_PENDIENTES
        )

        print("[STORAGE] Primera lectura eliminada")
        print("[STORAGE] Restantes:", restantes)

        return True

    except OSError as error:

        print("[STORAGE] Error eliminando lectura:", error)

        return False


# ==========================================
# GUARDAR LECTURA PENDIENTE
# ==========================================

def guardar_lectura_pendiente(datos):

    try:

        registro = ujson.dumps(datos)

        cantidad = contar_pendientes()

        # Si se alcanza el limite de almacenamiento,
        # eliminar el registro mas antiguo.

        if cantidad >= MAX_LECTURAS_PENDIENTES:

            print("[STORAGE] Limite alcanzado")

            if not eliminar_primera_pendiente():

                print("[STORAGE] No se pudo liberar espacio")

                return False

            cantidad -= 1

            print("[STORAGE] Lectura mas antigua descartada")

        # Agregar la nueva lectura al final del archivo.

        with open(ARCHIVO_PENDIENTES, "a") as archivo:

            archivo.write(registro + "\n")

        cantidad += 1

        print("[STORAGE] Lectura guardada localmente")
        print("[STORAGE] Pendientes:", cantidad)

        return True

    except (OSError, ValueError) as error:

        print("[STORAGE] Error guardando lectura:", error)

        return False


# ==========================================
# VERIFICAR EXISTENCIA DE LECTURAS
# ==========================================

def hay_pendientes():

    return contar_pendientes() > 0
