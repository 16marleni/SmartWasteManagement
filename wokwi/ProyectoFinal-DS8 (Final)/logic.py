
# ==========================================
# SMART WASTE MANAGEMENT
# MODULO DE LOGICA Y AUTOMATIZACION
# ==========================================

# Módulo encargado de determinar el estado del contenedor,
# controlar los actuadores y gestionar los comandos remotos.

import time

from config import (
    UMBRAL_MEDIO,
    UMBRAL_LLENO,
    TIEMPO_CIERRE_TAPA
)

from actuators import (
    controlar_led,
    abrir_tapa,
    cerrar_tapa,
    activar_alarma,
    desactivar_alarma
)


# ==========================================
# VARIABLES DE ESTADO
# ==========================================

# Estado interno de la tapa
tapa_abierta = False

# Tiempo del ultimo movimiento detectado
ultimo_movimiento = time.ticks_ms()

# None = control automatico
# True = apertura remota
# False = cierre remoto
modo_remoto = None


# ==========================================
# EVALUACION DEL ESTADO DEL CONTENEDOR
# ==========================================

def evaluar_estado(llenado):
    """Determina el estado del contenedor."""

    if llenado is None:
        return "ERROR"

    if llenado >= UMBRAL_LLENO:
        return "LLENO"

    elif llenado >= UMBRAL_MEDIO:
        return "CASI LLENO"

    return "DISPONIBLE"


# ==========================================
# CONTROL REMOTO MEDIANTE MQTT
# ==========================================

def establecer_control_remoto(comando, llenado):
    """Procesa los comandos remotos de apertura y cierre."""

    global tapa_abierta, modo_remoto

    estado = evaluar_estado(llenado)

    # El cierre remoto siempre esta permitido
    if comando == "cerrar":

        modo_remoto = False

        cerrar_tapa()
        tapa_abierta = False

        return "Tapa cerrada por comando remoto"

    # La apertura requiere condiciones seguras
    if comando == "abrir":

        if estado == "LLENO":

            cerrar_tapa()
            tapa_abierta = False
            modo_remoto = None

            return "RECHAZADO contenedor lleno"

        if estado == "ERROR":

            cerrar_tapa()
            tapa_abierta = False
            modo_remoto = None

            return "RECHAZADO lectura de llenado no valida"

        modo_remoto = True

        abrir_tapa()
        tapa_abierta = True

        return "Tapa abierta por comando remoto"

    return "Comando no reconocido"


# ==========================================
# ACTUALIZACION DE ACTUADORES
# ==========================================

def actualizar_actuadores(llenado, movimiento):
    """Actualiza los actuadores segun las condiciones."""

    global tapa_abierta
    global ultimo_movimiento
    global modo_remoto

    ahora = time.ticks_ms()

    estado = evaluar_estado(llenado)


    # --------------------------------------
    # CONTROL DE INDICADORES
    # --------------------------------------

    if estado == "DISPONIBLE":

        controlar_led("verde")
        desactivar_alarma()

    elif estado == "CASI LLENO":

        controlar_led("amarillo")
        desactivar_alarma()

    elif estado == "LLENO":

        controlar_led("rojo")
        activar_alarma()

        # La seguridad tiene prioridad sobre MQTT
        cerrar_tapa()

        tapa_abierta = False
        modo_remoto = None

        return estado, tapa_abierta

    else:

        controlar_led("apagado")
        desactivar_alarma()

        # Ante una lectura invalida se cierra la tapa
        cerrar_tapa()

        tapa_abierta = False
        modo_remoto = None

        return estado, tapa_abierta


    # --------------------------------------
    # CONTROL REMOTO
    # --------------------------------------

    if modo_remoto is True:

        if not tapa_abierta:

            abrir_tapa()
            tapa_abierta = True

        return estado, tapa_abierta


    if modo_remoto is False:

        if tapa_abierta:

            cerrar_tapa()
            tapa_abierta = False

        return estado, tapa_abierta


    # --------------------------------------
    # CONTROL AUTOMATICO MEDIANTE PIR
    # --------------------------------------

    if movimiento:

        ultimo_movimiento = ahora

        if not tapa_abierta:

            abrir_tapa()
            tapa_abierta = True

    elif tapa_abierta:

        tiempo_transcurrido = time.ticks_diff(
            ahora,
            ultimo_movimiento
        )

        if tiempo_transcurrido >= TIEMPO_CIERRE_TAPA:

            cerrar_tapa()
            tapa_abierta = False


    return estado, tapa_abierta
