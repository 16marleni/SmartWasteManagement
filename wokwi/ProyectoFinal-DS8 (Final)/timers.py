
# ==========================================
# SMART WASTE MANAGEMENT
# MODULO DE TEMPORIZADORES ASINCRONOS
# ==========================================

# Modulo encargado de programar eventos
# periodicos mediante temporizadores.
#
# Los callbacks solamente activan banderas.
# Las operaciones se ejecutan en main.py.

from machine import Timer
from machine import disable_irq, enable_irq

from config import (
    INTERVALO_ULTRASONICO,
    INTERVALO_AMBIENTE
)


# ==========================================
# CONFIGURACION
# ==========================================

INTERVALO_REPORTE = 3000


# ==========================================
# TEMPORIZADORES
# ==========================================

timer_ultrasonico = Timer()
timer_ambiente = Timer()
timer_reporte = Timer()


# ==========================================
# BANDERAS DE EVENTOS
# ==========================================

evento_ultrasonico = True
evento_ambiente = True
evento_reporte = True


# ==========================================
# CALLBACKS DE TEMPORIZADORES
# ==========================================

def callback_ultrasonico(timer):

    global evento_ultrasonico

    evento_ultrasonico = True


def callback_ambiente(timer):

    global evento_ambiente

    evento_ambiente = True


def callback_reporte(timer):

    global evento_reporte

    evento_reporte = True


# ==========================================
# INICIALIZACION DE TEMPORIZADORES
# ==========================================

def iniciar_temporizadores():

    timer_ultrasonico.init(
        period=INTERVALO_ULTRASONICO,
        mode=Timer.PERIODIC,
        callback=callback_ultrasonico
    )

    timer_ambiente.init(
        period=INTERVALO_AMBIENTE,
        mode=Timer.PERIODIC,
        callback=callback_ambiente
    )

    timer_reporte.init(
        period=INTERVALO_REPORTE,
        mode=Timer.PERIODIC,
        callback=callback_reporte
    )

    print("[TIMER] Temporizador ultrasonico iniciado")
    print("[TIMER] Intervalo:", INTERVALO_ULTRASONICO, "ms")

    print("[TIMER] Temporizador ambiente iniciado")
    print("[TIMER] Intervalo:", INTERVALO_AMBIENTE, "ms")

    print("[TIMER] Temporizador reporte iniciado")
    print("[TIMER] Intervalo:", INTERVALO_REPORTE, "ms")


# ==========================================
# CONSULTAR EVENTO ULTRASONICO
# ==========================================

def obtener_evento_ultrasonico():

    global evento_ultrasonico

    estado_irq = disable_irq()

    evento = evento_ultrasonico
    evento_ultrasonico = False

    enable_irq(estado_irq)

    return evento


# ==========================================
# CONSULTAR EVENTO AMBIENTE
# ==========================================

def obtener_evento_ambiente():

    global evento_ambiente

    estado_irq = disable_irq()

    evento = evento_ambiente
    evento_ambiente = False

    enable_irq(estado_irq)

    return evento


# ==========================================
# CONSULTAR EVENTO REPORTE
# ==========================================

def obtener_evento_reporte():

    global evento_reporte

    estado_irq = disable_irq()

    evento = evento_reporte
    evento_reporte = False

    enable_irq(estado_irq)

    return evento


# ==========================================
# DETENER TEMPORIZADORES
# ==========================================

def detener_temporizadores():

    timer_ultrasonico.deinit()
    timer_ambiente.deinit()
    timer_reporte.deinit()

    print("[TIMER] Temporizadores detenidos")
