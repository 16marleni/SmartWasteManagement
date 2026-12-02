
# ==========================================
# SMART WASTE MANAGEMENT
# MODULO DE ACTUADORES
# ==========================================

# Módulo encargado de controlar los actuadores el LED RGB, el servomotor y el buzzer.

# El servomotor utilizará PWM a 50 Hz.
# EL LED RGB será de cátodo común.

from machine import Pin, PWM

from config import (
    PIN_SERVO,
    PIN_LED_RED,
    PIN_LED_GREEN,
    PIN_LED_BLUE,
    PIN_BUZZER,
    FRECUENCIA_BUZZER,
    SERVO_CERRADO,
    SERVO_ABIERTO
)

# Inicializacion del LED RGB
led_red = Pin(PIN_LED_RED, Pin.OUT)
led_green = Pin(PIN_LED_GREEN, Pin.OUT)
led_blue = Pin(PIN_LED_BLUE, Pin.OUT)

# Inicializacion del servo
servo = PWM(Pin(PIN_SERVO))
servo.freq(50)

# Inicializacion del buzzer
buzzer = PWM(Pin(PIN_BUZZER))
buzzer.duty_u16(0)


def controlar_led(color):
    """Controla el LED RGB."""

    colores = {
        "verde": (0, 1, 0),
        "amarillo": (1, 1, 0),
        "rojo": (1, 0, 0),
        "apagado": (0, 0, 0)
    }

    estado = colores.get(color, (0, 0, 0))

    led_red.value(estado[0])
    led_green.value(estado[1])
    led_blue.value(estado[2])


def mover_servo(angulo):
    """Posiciona el servomotor entre 0 y 180 grados."""

    angulo = max(0, min(180, angulo))

    # Pulso entre 500 y 2500 microsegundos
    pulso = 500 + (angulo / 180) * 2000

    duty = int((pulso / 20000) * 65535)

    servo.duty_u16(duty)


def abrir_tapa():
    """Abre la tapa del contenedor."""

    mover_servo(SERVO_ABIERTO)


def cerrar_tapa():
    """Cierra la tapa del contenedor."""

    mover_servo(SERVO_CERRADO)


def activar_alarma():
    """Activa la alarma sonora."""

    buzzer.freq(FRECUENCIA_BUZZER)
    buzzer.duty_u16(32768)


def desactivar_alarma():
    """Desactiva la alarma sonora."""

    buzzer.duty_u16(0)


# Estado inicial de los actuadores
controlar_led("verde")
cerrar_tapa()
desactivar_alarma()
