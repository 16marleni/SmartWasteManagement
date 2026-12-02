
# ==========================================
# SMART WASTE MANAGEMENT
# MODULO DE SENSORES
# ==========================================

# Modulo encargado de obtener los datos de los tres sensores:
# - Medicion de distancia mediante HC-SR04.
# - Conversion de distancia a porcentaje de llenado.
# - Lectura de temperatura y humedad.
# - Deteccion de movimiento mediante interrupciones.

from machine import Pin, time_pulse_us
from machine import disable_irq, enable_irq

import dht
import time

from config import (
    PIN_DHT22,
    PIN_TRIG,
    PIN_ECHO,
    PIN_PIR,
    PROFUNDIDAD_CONTENEDOR
)


# ==========================================
# INICIALIZACION DE SENSORES
# ==========================================

trig = Pin(PIN_TRIG, Pin.OUT)
echo = Pin(PIN_ECHO, Pin.IN)

sensor_dht = dht.DHT22(Pin(PIN_DHT22))
sensor_pir = Pin(PIN_PIR, Pin.IN)

trig.value(0)


# ==========================================
# VARIABLES DE INTERRUPCION DEL PIR
# ==========================================

movimiento_pir = False
evento_pir = False


# ==========================================
# INTERRUPCION DE HARDWARE
# ==========================================

def interrupcion_pir(pin):
    """Registra los cambios de senal del sensor PIR."""

    global movimiento_pir
    global evento_pir

    movimiento_pir = pin.value() == 1
    evento_pir = True


# ==========================================
# CONFIGURAR INTERRUPCION DEL PIR
# ==========================================

def inicializar_interrupcion_pir():

    global movimiento_pir
    global evento_pir

    movimiento_pir = sensor_pir.value() == 1
    evento_pir = True

    sensor_pir.irq(
        trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING,
        handler=interrupcion_pir,
        hard=True
    )


# ==========================================
# CONSULTAR EVENTO DE MOVIMIENTO
# ==========================================

def obtener_evento_movimiento():
    """Recupera el evento registrado por la interrupcion."""

    global evento_pir

    estado_irq = disable_irq()

    evento = evento_pir
    movimiento = movimiento_pir

    evento_pir = False

    enable_irq(estado_irq)

    if evento:

        return movimiento

    return None


# ==========================================
# MEDICION DE DISTANCIA
# ==========================================

def medir_distancia():
    """Mide la distancia utilizando el HC-SR04."""

    trig.value(0)
    time.sleep_us(2)

    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    try:

        duracion = time_pulse_us(echo, 1, 30000)

        if duracion <= 0:
            return None

        distancia = (duracion * 0.0343) / 2

        if distancia < 2 or distancia > 400:
            return None

        return round(distancia, 2)

    except OSError:

        return None


# ==========================================
# CALCULAR PORCENTAJE DE LLENADO
# ==========================================

def calcular_llenado(distancia):
    """Calcula el porcentaje de llenado del contenedor."""

    if distancia is None:
        return None

    porcentaje = (
        (PROFUNDIDAD_CONTENEDOR - distancia)
        / PROFUNDIDAD_CONTENEDOR
    ) * 100

    porcentaje = max(0, min(100, porcentaje))

    return round(porcentaje, 2)


# ==========================================
# LECTURA DE TEMPERATURA Y HUMEDAD
# ==========================================

def leer_ambiente():
    """Obtiene temperatura y humedad del DHT22."""

    try:

        sensor_dht.measure()

        temperatura = sensor_dht.temperature()
        humedad = sensor_dht.humidity()

        return temperatura, humedad

    except OSError:

        return None, None


# ==========================================
# ESTADO ACTUAL DEL MOVIMIENTO
# ==========================================

def detectar_movimiento():
    """Devuelve el estado registrado por la interrupcion."""

    return movimiento_pir
