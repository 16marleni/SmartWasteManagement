
# ==========================================
# SMART WASTE MANAGEMENT
# PROGRAMA PRINCIPAL
# ==========================================

import time
import ujson

from mqtt_client import (
    conectar_mqtt,
    publicar_datos,
    suscribir_comandos,
    revisar_comandos,
    desconectar_mqtt
)

from sensors import (
    medir_distancia,
    calcular_llenado,
    leer_ambiente,
    inicializar_interrupcion_pir,
    obtener_evento_movimiento
)

from logic import (
    actualizar_actuadores,
    establecer_control_remoto
)

from timers import (
    iniciar_temporizadores,
    detener_temporizadores,
    obtener_evento_ultrasonico,
    obtener_evento_ambiente,
    obtener_evento_reporte
)

from telemetry import (
    enviar_lectura,
    reenviar_pendientes
)

from storage import contar_pendientes


# ==========================================
# VARIABLES DEL SISTEMA
# ==========================================

distancia = None
llenado = None
temperatura = None
humedad = None
movimiento = False

estado_actual = "INICIALIZANDO"

tapa_abierta_actual = False

cliente_mqtt = None


# ==========================================
# OBTENER DATOS DEL CONTENEDOR
# ==========================================

def obtener_datos():

    return {

        "distancia": distancia,
        "llenado": llenado,
        "temperatura": temperatura,
        "humedad": humedad,
        "movimiento": movimiento,
        "estado": estado_actual,
        "tapa_abierta": tapa_abierta_actual

    }


# ==========================================
# PROCESAR COMANDOS MQTT
# ==========================================

def procesar_mensaje_mqtt(topic, mensaje):

    try:

        comando_recibido = ujson.loads(
            mensaje.decode("utf-8")
        )

        comando = comando_recibido.get(
            "comando", ""
        )

        print("Comando MQTT recibido:", comando)

        if comando == "abrir" or comando == "cerrar":

            resultado = establecer_control_remoto(
                comando,
                llenado
            )

            respuesta = {

                "tipo": "respuesta",
                "comando": comando,
                "resultado": resultado

            }

            publicar_datos(
                cliente_mqtt,
                ujson.dumps(respuesta),
                qos=0
            )

            print("Respuesta:", resultado)

        elif comando == "estado":

            datos = obtener_datos()

            datos["tipo"] = "estado"

            publicar_datos(
                cliente_mqtt,
                ujson.dumps(datos),
                qos=0
            )

            print("Estado enviado por MQTT")

        else:

            print("Comando no reconocido:", comando)

    except Exception as error:

        print(
            "Error procesando comando MQTT:",
            error
        )


# ==========================================
# MOSTRAR REPORTE LOCAL
# ==========================================

def mostrar_reporte():

    print("------------------------------------")
    print("       ESTADO DEL CONTENEDOR")
    print("------------------------------------")

    if distancia is not None:

        print("Distancia:", distancia, "cm")
        print("Llenado:", llenado, "%")

    else:

        print("Distancia: SIN LECTURA")

    print("Estado:", estado_actual)

    if temperatura is not None:

        print("Temperatura:", temperatura, "C")
        print("Humedad:", humedad, "%")

    else:

        print("Ambiente: SIN LECTURA")

    print(
        "Movimiento:",
        "DETECTADO" if movimiento
        else "NO DETECTADO"
    )

    print(
        "Tapa:",
        "ABIERTA" if tapa_abierta_actual
        else "CERRADA"
    )

    try:

        print(
            "Lecturas pendientes:",
            contar_pendientes()
        )

    except OSError as error:

        print("[STORAGE] Error de consulta:", error)


# ==========================================
# INICIALIZACION DEL SISTEMA
# ==========================================

print("\n====================================")
print("     SMART WASTE MANAGEMENT")
print("     Sistema IoT de residuos")
print("====================================")

print("Iniciando sensores y actuadores...")


# ==========================================
# INTERRUPCIONES DE HARDWARE
# ==========================================

inicializar_interrupcion_pir()

print("[IRQ] Interrupcion de hardware PIR habilitada")

print("[IRQ] Deteccion por flanco ascendente y descendente")


# ==========================================
# ALMACENAMIENTO RESILIENTE
# ==========================================

print("[STORAGE] Almacenamiento resiliente habilitado")

try:

    print(
        "[STORAGE] Lecturas pendientes recuperadas:",
        contar_pendientes()
    )

except OSError as error:

    print("[STORAGE] Error de inicializacion:", error)


# ==========================================
# CONEXION MQTT
# ==========================================

suscribir_comandos(
    None,
    procesar_mensaje_mqtt
)

cliente_mqtt = conectar_mqtt()

if cliente_mqtt is not None:

    print("Conexion MQTT establecida correctamente")

else:

    print("No se pudo establecer MQTT inicialmente")

    print("El sistema continuara en modo local")

    print("Se intentara reconectar automaticamente")


# ==========================================
# TEMPORIZADORES ASINCRONOS
# ==========================================

iniciar_temporizadores()

print("Sistema operativo.\n")


# ==========================================
# CICLO PRINCIPAL
# ==========================================

try:

    while True:

        # ==================================
        # EVENTO DEL SENSOR ULTRASONICO
        # ==================================

        if obtener_evento_ultrasonico():

            distancia = medir_distancia()

            llenado = calcular_llenado(
                distancia
            )

        # ==================================
        # EVENTO DEL SENSOR AMBIENTAL
        # ==================================

        if obtener_evento_ambiente():

            temperatura, humedad = leer_ambiente()

        # ==================================
        # EVENTO DE INTERRUPCION PIR
        # ==================================

        evento_movimiento = obtener_evento_movimiento()

        if evento_movimiento is not None:

            if evento_movimiento != movimiento:

                if evento_movimiento:

                    print("[IRQ] PIR: Flanco ascendente (0 -> 1)")

                    print("[PIR] Movimiento detectado")

                else:

                    print("[IRQ] PIR: Flanco descendente (1 -> 0)")

                    print("[PIR] Movimiento finalizado")

            movimiento = evento_movimiento

        # ==================================
        # ACTUALIZAR ACTUADORES
        # ==================================

        estado_actual, tapa_abierta_actual = actualizar_actuadores(
            llenado,
            movimiento
        )

        # ==================================
        # EVENTO DE REPORTE PERIODICO
        # ==================================

        if obtener_evento_reporte():

            mostrar_reporte()

            datos = obtener_datos()

            # Publicar con QoS 1 o almacenar
            # localmente si falla la conexion.

            if not enviar_lectura(datos):

                print("[TELEMETRIA] No se pudo procesar la lectura")

        # ==================================
        # COMUNICACION MQTT
        # ==================================

        revisar_comandos()

        # ==================================
        # RECUPERAR LECTURAS PENDIENTES
        # ==================================

        reenviar_pendientes()

        # ==================================
        # PAUSA DEL CICLO PRINCIPAL
        # ==================================

        time.sleep_ms(50)


# ==========================================
# DETENCION DEL SISTEMA
# ==========================================

except KeyboardInterrupt:

    print("\n[SISTEMA] Detencion solicitada")

finally:

    detener_temporizadores()

    desconectar_mqtt()

    print("[SISTEMA] Programa finalizado")
